# UX-EVAL-R2 — Tur 2 bulguları doğrulama + R1 regresyon kontrolü + FIXLIST-R2

Görev: 5 persona R2 raporunu (`persona-p1..p5-report-r2.md`) ve R1 FIXLIST'ini
(`EVALUATION.md` F1–F12) kaynak kodla doğrulamak; **ürün kodu değiştirilmedi**
(bu dosya + WALKTHROUGH satırı dışında dokunma yok). Önce `git merge main`
yapıldı (STATE.md çakışması iki taraf korunarak çözüldü).

Sınıflar: **A** = gerçek kusur · **B** = persona yanılgısı (yüzey doğru/dürüst) ·
**C** = snapshot artefaktı (harness fixture/render eksikliği; ürün kusuru değil).
Şiddet: **1** bloklar · **2** sürttürür/yanıltır, iş tamamlanamaz ya da yanlış
anlaşılır · **3** kozmetik.

## ERKEN BİTİŞ KARARI (önce sonuç)

**Kriter karşılanmadı.** A-sınıfı: **sev-1 = 0, sev-2 = 2** (E2-1 log/db alt-komut
açıklamaları, E2-2 üye giriş/çıkış logu etiketi). Kriter "0 sev-1/sev-2 A"
olduğundan tur erken kapanmaz; R3 fix turu (yalnız FIXLIST-R2 F1+F2 sev-2 kartları
+ sev-3 toplu kart) ve ardından snapshot v3 ile yalnız etkilenen görevlerin
kısa tekrar koşusu önerilir. Sev-3 A bulgularının tamamı tek-cümle/tek-anahtar
düzeltmesidir; toplu kartta toplanabilir.

## SAYISAL ÖZET

- `cmd.*.help` anahtarı: TR=EN=DE **143'er** parite tam. Buna rağmen SURFACE-tr'de
  "**Açıklama yok.**" satırı **78 isabet / 39 benzersiz komut yolu** (her biri
  kategori sayfası + detay sayfasında iki kez render edilir). Tam listesi E2-1'de.
- `help.*`: 33 anahtarın TR=EN aynı olanı **0** (R1'deki 21 düzeltildi).
- Sonuç fixture'ları: SURFACE-tr'de "Örnek sonuç (statik fixture)" **372** satır;
  genel moderasyon şablonu ("`{cmd}` işlemi uygulandı ve #mod-log kanalına
  kaydedildi.", `fixtures.py:388`) **106** kez geçiyor — bunların hepsi ürün
  davranışı değil, harness şablonudur (E2-6, sınıf C).
- R2 puanları: P1 9/14 (R1 8/14), P2 tekrar koşusunda 0T/5K (P2-4, P2-7
  Başarısız→Kısmi), P3 5/10→toplam 9/14 (R1 8/14), P4 tekrar 6/10 (R1 4/10),
  P5 6/14 (aynı sayı, gerekçeler daraldı). Dil/çeviri cephesinde ilerleme gerçek
  ve kodla doğrulandı; puan tavanının nedeni artık ağırlıkla fixture'ların
  yanlış komuta ait örnekleri göstermesidir (sınıf C → harness v3).

---

## 1) R1 REGRESYON KONTROLÜ (F1–F12)

| Madde | Durum | Kanıt (dosya:satır) |
|---|---|---|
| F1 Parent'lı cmd özeti + çakışan anahtarlar | **DUZELDI** | `main.py:98-117` `_cmd_parent_name` + `_cmd_help_key_candidates` (`cmd.{parent}.{name}.help` → `cmd.{parent}-{name}.help` → bare); anahtarlar mevcut: `cmd.kayit-liste.help`, `cmd.yetki-liste.help`, `cmd.form-olustur.help`, `cmd.wallet-leaderboard.help` (locales, 143 anahtar). P3-7/P5-3/P5-7 çelişkileri R2'de de persona tarafından doğrulanıyor. |
| F2 Docstring `.help` bypass'ı | **DUZELDI** | `main.py:459-464` (grup) ve `:501-507` (komut): önce `_localized_cmd_help`, docstring yalnız anahtarsız fallback. İç notlar yorum satırına taşındı: `Commands/economy.py:1391`, `Commands/fun.py:1061` ("# Prefix-only: …100 global slash limit."). Kalan etki: anahtarı olmayan komutta docstring hâlâ tek-dilli fallback — E2-1'in kapsamını büyütür ama bypass kalkmıştır. |
| F3 `help.*` TR 21 anahtar | **DUZELDI** | Tarama: 33 `help.*` anahtarında TR=EN birebir aynı olan **0**. |
| F4 Eksik `cmd.*.help` kapsamı | **KISMEN** | level/rank/form/set/reward_add/oneripanel vb. eklendi (`cmd.level.help`, `cmd.rank.help`, `cmd.set.help` mevcut; 110→143 anahtar). Boşluk: log/db alt ağacı — 39 benzersiz yol hâlâ "Açıklama yok." (E2-1). |
| F5 Modpanel Warn butonu + etiketler | **DUZELDI** | `Commands/administration/moderation.py:2459` `btn_warn.label = _t("mod.panel_btn_warn")`; `:2555-2558` buton → `MemberSelectView("warn")`; 10 butonun etiketi de `mod.panel_btn_*` anahtarından (`:2450-2459`); üye-seçimi `warn`'ı `ReasonModal`'a bağlar (`:2419`). Etiket literal'leri (decorator `label="Kick"` vb.) `__init__`'te üzerine yazılıyor — kullanıcıya çıkmaz. |
| F6 9 noktada `loc` | **DUZELDI** | 9/9: `tickets.py:896`, `settings.py:82`, `automod.py:320`, `forms.py:1078`, `forums.py:412`, `giveaways.py:341`, `leveling.py:897`, `private_voice.py:635` (`VoiceSetupView(bot, loc=locale)`), `suggestions.py:343` — hepsi `loc=` geçiriyor. |
| F7 Dil paneli tek-dil | **DUZELDI** | `Commands/administration/language.py:267-288`: başlık/gövde `lang.panel_*` anahtarlarından `self.loc` ile; sabit çift-dilli literal kalmadı. `setup.language.*` ve `setup.main.opt_language_*` EN değerleri tek-dilli (örn. en `setup.language.title` = "🌐 Language"). P4-1 R2'de Tamamlandı. |
| F8 Log tür EN alias + `cmd.set.help` | **DUZELDI** (alias/`set`; alt-komut açıklamaları E2-1) | `settings.py:43-53` `LOG_TYPE_COLUMNS` message/voice/warning/application/invite/server/role alias'ları aynı kolonlara; `cmd.set.help` + `cmd.log-set.help` mevcut (tür listesi iki dilli sabit — kabul edilebilir, iki yazım da geçerli). |
| F9 Özelleştirilebilir karşılama | **DUZELDI** | Setup 11. sistem: `setup.py:2509` menü satırı, `:2566` dalı; panel `WelcomeSetupView` (`:2368`), metin modalı (`:2335`), Kaydet embed'i (`:2465-2468`); DB `welcome_settings` (`:2457-2460`, `core/onboarding.py` okur). P2-4 Başarısız→Kısmi (panel var; modal/içeriği snapshot'ta yok → E2-8/C). |
| F10 Kategori haritası + tur düzeltmeleri | **KISMEN** | Tur düzeltmeleri DÜZELDİ: Sonraki/Turu Bitir butonları `core/onboarding.py:440-455`, kapanış embed'i `build_tour_done_embed` `:270` (tıklanınca `:476-480` gönderilir; snapshot tıklama render etmez → P1-1 kapanış şikâyeti C), XP açıklaması `tour.category_seviye_intro` (tr/en), tur `/leaderboard xp` satırı. **Kategori haritası BOŞLUK**: `_HELP_CATEGORY_KEYS` (`main.py:76-87`) hâlâ 10 kayıt; "Destek ve İletişim" (`Commands/tickets.py:759`) haritada yok ve `help.category_destek` anahtarı **3 dilde de yok** → E2-3. |
| F11 Küçük metinler | **KISMEN** | Düzeldi: yetki hatası okunur etiket + ipucu (`core/command_errors.py:218` `_perm_labels`, `:288-299` `missing_permissions_hint` ekler; P3-3V Tamamlandı); ticket açıklaması "panelden veya Web Dashboard" (E18); `form olustur` describe'ları `locale_str` + yerelleştirilmiş Choice'lar (`Commands/forms.py:1149-1172`); suggest çıplak-komut ayrımı tek cümle (`cmd.suggest.help`, P5-6 doğruluyor); giveaway `end` zorunlu `<message_id>` + kaynak cümlesi (`Commands/giveaways.py:435-438`). Kalanlar → E2-10 (ticket buton adı uyumsuzluğu), E2-11 (özel-rol hatası ipucusuz), E2-12 (cooldown `****`), E2-5/E2-13. |
| F12 Setup durum özeti | **DUZELDI** (bir alt-boşlukla) | `setup.py:2007-2010` `_SYSTEM_STATUS_ORDER`, `:2117-2175` `_fetch_system_status`, `:2177+` `_format_system_status`, ana menü embed'ine ekli (`:2194-2200`). Alt-boşluk: 11. sistem Karşılama (`setup.py:2509`) status listesinde yok → E2-4. |

Özet: **DUZELDI 8 · KISMEN 3 (F4, F10, F11) · BOŞLUK 1 (F10 kategori haritası).**

---

## 2) R2 BULGULARI

| ID | Persona+Görev | Sınıf | Şid. | Kanıt (kod:satır + alıntı) | Minimal fix | Dosyalar |
|---|---|---|---|---|---|---|
| E2-1 | P2-2, P4-5: `log mod` vb. "Açıklama yok./No description."; ayrıca `log warn` yanlış özet gösteriyor | **A** | **2** | SURFACE-tr/en'de 78 isabet / **39 benzersiz yol**: `log {app,invite,mod,role,server,text,ticket,voice}` (8), `db {app,invite,mod,role,server,text,ticket,voice}` (8), ve seviye-2 altıncılar: `app {accept,create,reject}`, `invite {create,use}`, `mod {channel,msg,role}`, `role {add,remove}`, `server {emoji,perm,role,update}`, `text {delete,edit}`, `ticket {close,create}`, `voice {join,stream,switch}`, `warn {add,remove}` (23). Kök: bu düğümlerin hiçbiri için `cmd.log-*.help`/`cmd.{parent}-{name}.help` anahtarı yok; `_cmd_help_summary` (`main.py:135-140`) `help.no_description`'a düşer. Tanımlar: `settings.py:131-265` (log grubu — docstring'siz `@log.group/@*.command`'lar), `db_settings.py:163+` (db grubu). Ayrıca `log warn` satırı "Bir üyeye uyarı verir…" diyor (SURFACE-tr:725): bare fallback `cmd.warn.help` (`main.py:111-117`) yanlış komutun özetini basıyor. `log set` açıklı çünkü `cmd.log-set.help` var. | Log/db grupları için parent'lı anahtarlar: 8 üst (`cmd.log-app.help` …) + 23 alt (`cmd.log-mod-role.help` kalıbı `cmd.{parent}-{grandparent}-{name}` ya da mevcut iki-seviye aday üretimine grandparent ekle) ×3 dil; `cmd.log-warn.help` ayrı anahtar (bare `cmd.warn.help`'e düşmeyi keser). Alternatif ucuz yol: her toggle komutuna tek-satır TR/EN docstring + summary'nin docstring fallback'ini kullan (ama docstring tek-dilli — anahtar yolu doğru). | `locales/tr.json`, `locales/en.json`, `locales/de.json`, (gerekirse) `main.py:111-117` |
| E2-2 | P2-2: üye giriş/çıkışını hangi türün tuttuğu etiketsiz | **A** | **2** | Log türleri (`settings.py:43-53`) ve şalter etiketleri (`logsys.label_*`, 22 etiket) arasında üye "katılma/ayrılma" şalteri yok. Gerçekte katılım, davet düşümüyle **davet** kanalına yazılır (`Events/invites.py:84-117` `on_member_join` → invite log kanalı; `events.invites.invite_use_text` "Davetle Katıldı…") ve ayrılışta rol dökümü **rol** kanalına gider (`Events/members.py:104-117`). Hiçbir yüzey etiketi bunu söylemez; "giriş/çıkış" aramasının tek isabeti ses logu. | Etiketlere dürüst cümle: davet kategorisi açıklamasına "Üyenin davetle katılımı buraya düşer", rol kategorisine "Ayrılan üyenin rol dökümü buraya düşer" (ya da yeni `uye` türü+şalteri — özellik kartı). Birincisi minimal fix. | `locales/*.json` (`setup.log.cat_*_desc` / grup açıklamaları), gerekirse `Events/invites.py`, `Events/members.py` (yok) |
| E2-3 | P4-3: EN yardımda "Destek ve İletişim" TR kaldı | **A** | 3 | F10 boşluğu: `_HELP_CATEGORY_KEYS` (`main.py:76-87`) 10 kayıt; kaza `Tickets.category = "Destek ve İletişim"` (`tickets.py:759`); `help.category_destek` anahtarı 3 dilde de **yok**; `_help_category_name` (`main.py:90-95`) bilinmeyeni ham döndürür. SURFACE-en:23,296-298,508. | Haritaya `"Destek ve İletişim": "help.category_destek"` + 3 dilde anahtar (TR "Destek ve İletişim", EN "Support & Contact", DE "Support & Kontakt"). | `main.py`, `locales/*.json` |
| E2-4 | P2-1: durum özetinde Karşılama yok (menü 11, özet 10) | **A** | 3 | `_SYSTEM_STATUS_ORDER` 10 anahtar (`setup.py:2007-2010`); menü 11 seçenek (`setup.py:2499-2510`, `value="welcome"` dahil). `_fetch_system_status` welcome okumuyor (`:2117-2175`). | Order'a `welcome` ekle; `_fetch_system_status`'a `welcome_settings` satır varlığı/kurulu predicate'i (satır var ∨ custom metin ∨ kanal). | `Commands/administration/setup.py`, gerekirse `core/onboarding.py` (`fetch_welcome_settings`) |
| E2-5 | P3-6, P5-4, P5-6, P1-5, P3-2/5/7: süre dili ikiliği + köşeli-parantez zorunluluk belirsizliği | **A** (süre dili + işlevsel-zorunlu alanlar) / **B+C** (snapshot slash satırı) | 3 | İki gerçek sözdizimi: panel `parse_timeout_duration` bileşik w-d-h-m (`moderation.py:1929-1930`, modal etiketi `:2261`, yerelleştirme `mod.modal_timeout_duration_label`) vs komut `minutes: int` (`:649-660`). Bracket cephesi: snapshot slash satırı `required` bayrağından `<x>`/`[x]` üretir (`snapshot.py:619-624`) — Discord'da da aynısı görünür; sorun, **işlevsel olarak zorunlu ama Optional imzalı** alanlarda boş-bırakma davranışının yardımda yazmaması: `reward_add` (`leveling.py:905` `level/role=None`, eksikte hata `:912-917`), `suggest channel` (`suggestions.py:448-461`, eksikte kullanım embed'i), `purge` (`moderation.py:816-834`, eksikte panel), `kayit uyarilar` (`:1159-1182`, eksikte üye seçimi — burada `[user]` doğru ve çözümü var ama yardım sayfası söylemiyor). Tersi doğru olanlar: `giveaway start` eksikte panel açar (`giveaways.py:367-381`) — `[duration]` dürüst. | (a) Komut yardımına tek satır: "Panel: bileşik süre `1d2h30m`; komut: yalnız dakika (`minutes`)" — `cmd.timeout.help`/`mod.usage_timeout_desc`'e. (b) `help.syntax_format` yanına legend satırı ("`<>` zorunlu, `[]` isteğe bağlı; boş bırakılırsa seçim/kullanım paneli açılır") ya da her Optional-ama-gerekli komutun usage'ına tek cümle. (c) Harness v3: slash satırına "(boş → panel/kullanım)" notu (bkz. §4). | `locales/*.json`, `Commands/administration/moderation.py`, `Commands/leveling.py`, `Commands/suggestions.py` (usage metinleri) |
| E2-6 | P5-1/5/6/7, P1-3/5/7, P3-2/7, P2-2/7: sonuç fixture'ları yanlış komutun örneğini gösteriyor | **C** | — (harness) | `fixtures.result_example()` (`fixtures.py:436-453`): tam ad yoksa **ilk token**'a düşer (`qualified_name.split(" ")[0]`, `:444-448`). Sonuçlar: `giveaway {start,end,list,reroll}`'ün beşi de "**Çekiliş başlatıldı…**" (`fixtures.py:268` "giveaway" girdisi; SURFACE-tr'de 5 kez); `leaderboard {xp,voice}` "**En zengin üyeler listelendi.**" (`:260`); her `wallet *` "**Bakiye: 1.250**" (`:255`); `suggest channel` "Öneriniz … paylaşıldı" (`:266` — gerçek onay `suggestions.py:465-474` kanal ayarını basar); `level reward_add` "Seviye ayarları gösterildi." (`:262` — gerçek `leveling.py:929-933` added embed'i); `kayit liste/uyarilar` "**Üye kaydı oluşturuldu.**" (`:281` — gerçekler `moderation.py:1863` modlogs_empty/liste ve `:1109` warns_empty); `timeout untimeout` "susturuldu" (`:241` ilk-token "timeout"). | Harness v3 spec (§4): fixture eşlemesi tam-nitelikli-ad zorunlu; ilk-token fallback kaldırılır, alt-komut için cog şablonu da yoksa satır **atılır** (yanlış örnek > örnek yok). | yalnız `docs/night-shift/ux-sim/fixtures.py` (harness kartı) |
| E2-7 | P2-2/7, P4-5: "`yetki liste` işlemi uygulandı ve #mod-log'a kaydedildi" onay kalıbı | **C** | — (harness) | Satır ürün kodu değil: moderasyon cog şablonu `fixtures.py:388`, eşleme `:449-453` (`_COG_TEMPLATE_HINTS` "settings/permissions" → moderation). Gerçek `yetki liste` liste embed'i gönderir (`permissions.py:465-471` ve panel-liste `:614-632`); `log set` gerçeği `settings.py:101` `logsys.log_set_ok` (tür+kanal adlandırır). Yüzeydeki 106 şablon satırının tamamı bu kaynaktan. | E2-6 ile aynı harness fix'i; şablon cümlesi "kaydedildi" iddiasını komut tipinden bağımsız kuramaz — v3'te şablonlar yalnız EMİN-olunan mutasyon komutlarında (denylist: `*liste*`, `*list`, `uyarilar`, `history`…) kullanılsın. | yalnız harness |
| E2-8 | P2-3V/P3-1 (warn formu), P5-1V (giveawaypanel formu), P2-4 (karşılama modalı), P3-5 (purge onayı) | **C** | — (harness; kodda var) | Dördü de kodda mevcut: warn — buton `moderation.py:2555-2558` → `MemberSelectView("warn")` → `ReasonModal` (`:2419`); snapshot `_modpanel_subviews` yalnız kick/ban/softban/timeout listeler (`snapshot.py:716,729-730`) — warn atlanmış. Giveaway paneli — `GiveawayStartModal` (`giveaways.py:693-714`, süre+ödül alanları yerelleştirilmiş) + `GiveawayStartPanelView`; snapshot yalnız setup-dropdown alt görünümlerini render eder (`snapshot.py:758+`), komut panelini değil. Karşılama modalı — `setup.py:2335-2362` `WelcomeTextModal`, kaydetme geri bildirimi `:2465-2468`. Purge onayı — `PurgeModal` → `mod.summary_purge` (`moderation.py:2328`) → `_show_confirm` (`:2330`); snapshot `ModConfirmView`'i bağlamsız genel render eder (`snapshot.py:745-752`) — persona onay çiftini yavaş-modu akışının altında görüp purge'a bağlayamıyor. | Harness v3 (§4): `_modpanel_subviews`'a warn; giveawaypanel komut view/modal render'ı; welcome modal render'ı; confirm embed'inin summary metniyle birlikte akış-akış render'ı. | yalnız harness |
| E2-9 | P1-3 (banka), P1-7 (ürün listesi), P3-2 ("kayıt yok"), P1-1 (tur kapanışı), P2-1/P4-2 (kurulum kapanışı), P5-5 (liste çıktısı/kazanan) | **C** (çoğu) / **B** (global kapanış) | — | Hepsinin gerçek metni kodda var: wallet cüzdan+banka+toplam alanları (`economy.py:891-893`); market ürün+fiyat listesi (`economy.py:1367-1380`); `mod.warns_empty` (`moderation.py:1109`); tur kapanış embed'i (`core/onboarding.py:270,476`); her setup sisteminin saved/quick_done embed'leri (`setup.ticket.saved_*` vb.); giveaway liste girdisi `message_id` basıyor (`giveaways.py:616` `list_entry_body`) ve bitiş `end_done_*` embed'i kazananı duyurur (`:465-473`). Snapshot tıklama/sonuç render etmediği için görünmezler. **B kısmı**: global "kurulum tamamlandı" ekranı ürün tasarımında yok (sistemler bağımsız; durum özeti F12 ile cevabı verir) — persona beklentisi karşılanamaz değil, tanımsız. | Harness v3: örnek sonuçlar gerçek render'dan (ya da el-fixture'da doğru komuta eşlenmiş gerçek metinden). Ürün fix'i yok. | yalnız harness |
| E2-10 | P4-2V: gövde "**Send Ticket Menu**" diyor, buton "**Send Support Panel**" | **A** | 3 | Gövde `ticket.setup_description` (en: "Click the **Send Ticket Menu** button…", tr: "**Ticket Menüsü Gönder** butonuna…") vs buton `setup.ticket.send_panel_btn` = "📩 Send Support Panel" / "📩 Destek Paneli Gönder" (`locales/en.json:1421`; basan yer `setup.py:575`). TR'de de uyumsuz. | Gövde metnindeki buton adını güncel etikete çek (iki dizeyi de) ya da ikisini aynı anahtardan besle. | `locales/tr.json`, `locales/en.json`, `locales/de.json` |
| E2-11 | P3 kalan-7: özel-rol hatası ipucusuz/eski metin | **A** | 3 | Ana yetki yolu düzeldi (`_perm_labels` + `missing_permissions_hint`, `core/command_errors.py:218,288-299`) ama özel-rol yolu ayrı: `errors.special_role_required` = "Web Panel üzerinden atanan özel role sahip değilsiniz." (`locales/tr.json:28`) — rol adı da "yöneticinden iste" ipucu da yok; `CommandNotAllowed` dalı (`core/command_errors.py:254-258`) ipucu satırını ana yoldaki gibi eklemiyor. (Not: `errors.permission_denied_body`'e ipucu eklenmiş — `locales/tr.json:22` — ama o anahtar bu yolda kullanılmıyor.) | `special_role_required` metnine ipucu cümlesi ekle (ana yoldakiyle aynı kalıp) ya da `_keyed_body` dalında aynı hint'i ekle. | `locales/*.json`, `core/command_errors.py` |
| E2-12 | P1-V1: cooldown'da ham `****37 saniye****` | **A** | 3 | Çifte kalınlık: `errors.cooldown_body` = "**{wait}**" (`locales/tr.json:102`, EN/DE aynı kalıp) ve süre biçimleri zaten kalın: `errors.duration_seconds` = "**{count} saniye**" (`:128`) → `****37 saniye****` (SURFACE-tr:5062). | Bir tarafı tek kalınlığa indir: biçim anahtarlarından `**` kaldır ya da cooldown_body'deki sarmalayı kaldır (3 dil, duration_* anahtar ailesinin tamamı taranmalı). | `locales/*.json` |
| E2-13 | P4-7V temiz ama genel desen: `[member]`/`[uye]`/`[kullanici]`/`[user]` karışıklığı; TR'de `[@üye]` artığı | **A** (artık) + **B/C** (sınırlama) | 3 | Rank düzeldi (docstring `leveling.py:830` `[@member]`, slash satırı `[member]`) ama hata yolu metni TR'de hâlâ `[@üye]`: `leveling.rank.usage_line` TR = "{prefix}rank [@üye]" (kullanan yer `leveling.py:838-843`). Genel desen sınırlamadır: slash parametre **adı** yerelleştirilemez (Discord), kod adları `uye` (`Commands/fun.py:1469` vb., EN yüzeyde `[uye]` ×24), `kullanici` (`economy.py:868`) olarak kalır; açıklamalar (`describe`) yerelleştirilidir. Persona için kabul edilebilir sınır R1 E31'de de böyleydi. | `rank.usage_line` TR değerini `[@member]` yap (docstring ile aynı). Parametre adı deseni: dokunma (Discord sınırı) — istenirse `uye`→`member` toplu rename ayrı kozmetik kart. | `locales/tr.json` |
| E2-14 | P1-4: "kalan XP" ekranda yazmıyor | **A** | 3 | Rank fallback embed'i yalnız `{xp} / {needed} XP` basar (`leveling.rank.xp_value`; basan yer `leveling.py:853`). Ana yol görsel karttır (`:845-860`); progress bar görsel olarak doluluk gösterir ama kalan sayı metni hiçbir yüzeyde yok. | `xp_value`'a kalan ekle: "`{xp} / {needed} XP — {remaining} kaldı`" (remaining = needed−xp kodda hesaplanır). | `Commands/leveling.py`, `locales/*.json` |
| E2-15 | P5-2/V2: setup üzerinden girişte Hızlı-Kurulum açıklaması yok | **A** (+C) | 3 | Doğrudan `/oda-kurulum` paneli iki yolu da anlatır (`private_voice.py:631-632` alanları; değerler: "Kategori ve hub kanalı otomatik oluşturulur" / "Hazır bir ses kanalını hub olarak seçebilirsiniz"). Ama `/setup` menüsünden açılan embed yalnız `setup.voice.setup_desc` basar (`setup.py` voice dalı `_embed(...)`) — alanlar yok. Snapshot setup render'ı da alanları göstermez (C tarafı). | Setup voice dalının embed'ine aynı iki alan cümlesini ekle (anahtarlar mevcut). | `Commands/administration/setup.py` |
| E2-16 | P1-5 (pay onayı), P3-2/7 (panelde geçmiş butonu, "bu hafta" filtresi), P2-5 (hazır "sorumlu yap"), P5-4 (rol hiyerarşi uyarısı), P4-1 (çift-dilli dil kapısı), P2-1/P4-2 (global kapanış) | **B** | 3 | Yüzey vaat etmiyor: `/pay` onay adımı yok, doğrudan başarı embed'i var (`economy.py:2539` `pay_success_*`); ModPanelView'da geçmiş butonu yok (10 buton, `moderation.py:2450-2459`) — geçmiş yalnız `kayit liste` komutu (`:1841-1852`, tarih parametresi yok, `limit` var); `yetki` iki yolu dokümante (`rol-ekle`/`panel-ekle`); `reward_add` hiyerarşi denetimi yapmaz ama yüzeyde uyarı vaadi de yok (kayıt `leveling.py:924-933`); tur-öncesi dil kapısı seçim-öncesi ekran, çift-dilli olması tasarım (R1 B3 sürüyor). | Yok (istenirse özellik kartları: panel Geçmiş butonu, tarih filtresi, hiyerarşi uyarısı). | — |
| E2-17 | P2-4 küçük: ipucu yalnız `{member}` örneği veriyor | **B** | 3 | İpucu kalıbı söylüyor: "süslü parantezle kullanabilirsin (ör. {member})" (`setup.welcome.placeholder_hint`); üçü de çalışır (`core/onboarding.py:189-196` `{member}/{guild}/{mention}` replace). `{mention}`'ı harfiyen yazan satır modal placeholder'ında da yok ama kalıp örnekten çıkarılabilir. | İstenirse ipucuna üçünü de yaz (tek satır, sev-3 kozmetik — opsiyonel). | `locales/*.json` (opsiyonel) |
| E2-18 | P5-3: `form_id` biçimi / `form_turu` değerleri yüzeyde yok | **C** (B boyutu) | — | İkisi de gerçek slash yüzeyinde var: describe = "Formun benzersiz ID'si (ör. itiraf, kayit)" (`locales/tr.json:2369`, EN `:2374`) ve Choice listesi yerelleştirilmiş (`forms.py:1149-1153` type_log_only/role/auto_publish). Önek yardım sayfası describe/choice render etmez; snapshot da etmez. Persona slash kullanıcısı olsaydı ikisini de görürdü. | Harness v3: usage satırında Choice değerleri + describe metni render'ı (§4). Ürün değişikliği gerekmez. | yalnız harness |

### Tema cevapları (kısaca)

- **"Açıklama yok." kapsamı:** 39 benzersiz yol (8 log üst + 8 db üst + 23 ikinci
  seviye toggle) + 1 yanlış-özet (`log warn` → bare `cmd.warn.help`). Kök: log/db
  ağacının hiçbir düğümüne `cmd.{log|db}-*.help` anahtarı bağlanmamış; grup
  komutlarının docstring'leri de yok (`settings.py:131-265` — her biri yalnız
  kullanım embed'i gönderiyor). F4'te bu ağaç atlanmış.
- **Kategori "Destek ve İletişim":** F10 harita kaydı gerçekten işlenmemiş
  (E2-3). `main.py:76-87`'de hâlâ yok, anahtar 3 dilde yok.
- **Fixture eşlemesi:** bozuk ve sistematik (E2-6/E2-7). İlk-token fallback
  (`fixtures.py:444-448`) + cog-şablon fallback'i (`:449-453`) neredeyse her
  alt-komuta yanlış-genel bir "sonuç" basıyor. Bu, R2 puan tavanının ana nedeni —
  ama ürünün değil harness'ın kusuru (sınıf C).
- **Panel içleri:** dördü de kodda var, snapshot render'ında yok/soyut (E2-8).
  `kayit/history` panel butonu ise kodda da yok ama yüzey vaat etmiyor (B, E2-16).
- **Süre dili:** iki gerçek sözdizimi yan yana, ikisi de çalışıyor; çelişki
  dokümantasyon eksikliği (E2-5a).
- **Onay kalıbı (`#mod-log`'a kaydedildi`):** gerçek akışta **yok** — satır
  tamamen harness şablonu (`fixtures.py:388`). Gerçek liste komutları liste
  embed'i, gerçek mutasyonlar değişkenli onay embed'i basar.

## 3) KÖK NEDENLER

- **K1 — log/db ağacı anahtarlandırılmamış.** F4 üst-düzey komutları kapsadı ama
  `log`/`db` iç ağacını (31+ düğüm) atladı; üstüne bare-fallback `log warn`'ı
  yanlış özetle kirletiyor. Anahtar üretimi parent-tabanlı olduktan sonra bu
  ağaç için anahtar seti hiç çıkarılmamış.
- **K2 — F10 kısmen uygulanmış.** Tur düzeltmeleri tamam; kategori haritası
  maddesi (tek satır + 3 anahtar) düşmüş. Doğrulama testi kategori↔harita
  paritesi bakmadığı için görünmez kalmış.
- **K3 — Harness fixture'ları "her sayfada bir sonuç" varsayımıyla üretildi.**
  İlk-token + cog-şablonu fallback'leri doğruluk yerine doluluk seçti; persona
  puanları buna takıldı. V2'nin asıl kazancı olan "sonuç örnekleri" bu yüzden
  güvenilmez etiketlendi ve R2'de puanlar yine tavana çarptı.
- **K4 — Snapshot yalnız giriş görünümlerini render ediyor.** Modal/confirm/
  done akışları (warn formu, giveaway formu, welcome modalı, tur kapanışı,
  setup saved embed'leri) kodda var ama yüzeyde yok — persona "panel içi boş"
  diyor (doğru gözlem, yanlış katman).
- **K5 — F11 kuyruğu uzun, doğrulama spot-checks'te kalmış.** Ana yetki yolu
  düzeldi ama özel-rol varyantı, ticket buton adı, cooldown çifte kalınlığı,
  rank usage_line TR artığı gibi aynı ailenin kardeş satırları atlanmış.

## 4) FIXLIST-R2 (dosya-gruplu; paralel kartlara bölünebilir)

### F1-R2 [sev2] log/db alt-ağacı açıklamaları — E2-1
- Dosyalar: `locales/tr.json`, `locales/en.json`, `locales/de.json`; (gerekirse `main.py:111-117` aday listesine grandparent ekleme)
- İş: 8 `cmd.log-*.help` + 8 `cmd.db-*.help` üst anahtarı; 23 ikinci-seviye toggle için `cmd.log-{grup}-{name}.help` kalıbında anahtarlar (aday üretimi grandparent'ı da denesin) ×3 dil. `cmd.log-warn.help` ayrı (bare `cmd.warn.help` kirlenmesini keser). Metinler `logsys.label_*` etiketlerinden türetilebilir ("X şalterini aç/kapat").
- Kart boyutu: 1 kart. Kabul: SURFACE'de "Açıklama yok." = 0; `log warn` satırı log uyarı şalterini anlatır.

### F2-R2 [sev2] Üye katılım/ayrılış logu etiketi — E2-2
- Dosyalar: `locales/*.json` (grup açıklamaları)
- İş: Davet kategorisi açıklamasına "Üyelerin davetle katılımı buraya yazılır"; Rol kategorisine "Ayrılan üyenin rol dökümü buraya yazılır". (Yeni tür istenirse ayrı özellik kartı — bu kart etiket dürüstlüğü.)
- Kart boyutu: 1 kart (F1 ile aynı locale dosyaları — aynı karta birleştirilebilir).

### F3-R2 [sev3] Kategori haritası — E2-3
- Dosyalar: `main.py:76-87`, `locales/*.json`
- İş: `"Destek ve İletişim": "help.category_destek"` + 3 dilde anahtar. İsteğe bağlı: kategori↔harita paritesi testi.
- Kart boyutu: yarım saat.

### F4-R2 [sev3] Setup durum özetine Karşılama — E2-4
- Dosyalar: `Commands/administration/setup.py`
- İş: `_SYSTEM_STATUS_ORDER`'a `welcome`; `_fetch_system_status`'a `welcome_settings` predicate'i.
- Kart boyutu: ~1 saat.

### F5-R2 [sev3] Küçük metin demeti (F11 kuyruğu) — E2-10, E2-11, E2-12, E2-13 (TR artığı), E2-14, E2-15
- Dosyalar: `locales/*.json`, `Commands/leveling.py:830-860` (kalan XP hesabı), `Commands/administration/setup.py` (voice embed alanları)
- İş: (a) ticket gövde buton adı = gerçek etiket; (b) `special_role_required`'a ipucu; (c) cooldown çifte `**` tekilleştirme (duration_* ailesi); (d) `leveling.rank.usage_line` TR `[@member]`; (e) xp_value'ya kalan; (f) setup voice embed'ine quick/existing alanları.
- Kart boyutu: 1 kart, parçalanabilir.

### F6-R2 [sev3] Süre-dili + bracket legend — E2-5
- Dosyalar: `locales/*.json` (`cmd.timeout.help`, `mod.usage_timeout_desc`, `help.syntax_format`), (istenirse) `Commands/suggestions.py`/`Commands/leveling.py` usage docstring'leri
- İş: Timeout yardım metnine "Panel: `1d2h30m` bileşik · Komut: yalnız dakika" tek cümlesi; syntax legend satırı ("<> zorunlu [] isteğe bağlı; boş bırakınca seçim/kullanım açılır").
- Kart boyutu: 1 kart (F5 ile birleşebilir).

### Harness v3 (ürün kartı DEĞİL — E2-6, E2-7, E2-8, E2-9, E2-18)
1. **Fixture eşlemesi tam-ad zorunlu olsun.** `result_example`'daki ilk-token
   fallback kaldırılsın (`fixtures.py:444-448`); alt-komut için ele-yapımı
   fixture yoksa sonuç satırı **basılmasın**. Öncelikli ele-fixture seti:
   `giveaway end` (kazanan embed'i), `giveaway list` (id'li liste),
   `leaderboard xp`/`voice` (tablo örneği: isim/sıra/puan), `wallet` (banka
   dahil), `suggest channel` (kanal-set onayı), `level reward_add` (added
   embed'i), `kayit liste`/`kayit uyarilar` (liste + boş durumu),
   `timeout untimeout`, `yetki liste` (liste embed'i), `log set` (tür+kanal
   adlandıran gerçek onay).
2. **Cog şablonu denylist'li olsun:** `*liste*`, `*list*`, `uyarilar`,
   `history/modlogs`, soru-cevap/sorgu komutlarında "kaydedildi" şablonu asla.
   Şablon kalacaksa metni nötr olsun ("{cmd} çalıştırıldı; sonuç gösterildi" —
   "kaydedildi" iddiası yalnız mutasyon fixture'ında).
3. **Panel içleri akış-akış:** `_modpanel_subviews`'a warn (üye seçimi +
   ReasonModal) ekle (`snapshot.py:716,729`); `ModConfirmView` her akış için
   kendi summary metniyle render edilsin (purge özeti görünür olsun).
4. **Komut panelleri:** `giveawaypanel` view+modalı, setup Welcome modalı
   render edilsin (setup alt görünümleri yalnız dropdown-view'ları değil,
   modal'ları da).
5. **Tıklama-sonrası kapanışlar:** tur done embed'i, setup saved/quick_done
   embed'leri bölüm sonuna statik örnek olarak eklensin.
6. **Slash satırında Choice/describe:** `_slash_usage` (`snapshot.py:619-626`)
   seçimli parametrelerde değerleri göstersin (`<seviye: read|write>`,
   `<form_turu>` choice adları) ve Optional alanlara "(boş → panel/kullanım)"
   notu düşülebilsin.
7. **İç içe sayfa başlıkları:** ikinci-seviye toggle sayfaları tam nitelikli
   yolla başlasın (`f.log warn add` var; kategori listesinde `warn add` çıplak
   görünümü F1-R2 anahtarlarıyla düzelince kabul edilebilir).

## KAPSAM NOTU

Bu kartta yalnız `docs/night-shift/ux-sim/EVALUATION-R2.md` ve WALKTHROUGH
satırı yazıldı. Ürün kodu/test/snapshot'a dokunulmadı; commit yereldir, push yok.
R1 regresyon hükümleri, R2 bulgularının A/B/C ayrımı ve her alıntı kod satırıyla
çapraz doğrulandı; SURFACE sayımları bu ağaçtaki güncel snapshot'tandır
(merge sonrası `SURFACE-tr.md`: "Açıklama yok." 78, fixture 372).
