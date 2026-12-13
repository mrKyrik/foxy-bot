# EVALUATION-EMU — Canlı emulator persona bulgularının kaynak-kod doğrulaması

Kapsam: `emu-runs/persona-p{1,2,3,4,5}-report.md` (+ P3 transcript, P4 report-emu)
oturumlarında kaydedilen her bulgu, ürün kodu ve emülatör motoruyla satır satır
karşılaştırıldı. **Kod değiştirilmedi; bu rapor tek çıktılardandır.** Analiz,
`git merge main` sonrası ağaçta yapıldı (STATE.md çakışması iki taraf korunarak).

Sınıflar: **A** = gerçek ürün kusuru · **B** = emülatör fixture/motor boşluğu
(ürün doğru, ortam eksik) · **C** = persona yanılgısı (yüzey ürünle aynıydı).
Şiddet: **1** bloklar · **2** sürttürür/yanıltır · **3** kozmetik.

## Özet sayımlar

| Sınıf | sev-1 | sev-2 | sev-3 | Not |
|---|---|---|---|---|
| A (ürün) | 1 | 3 | 7 | EMU-07 tek başına sev-1; EMU-01+02 aynı kök kart |
| B (emülatör) | 0 | 5 | 4 | Persona×yetki eşlemesi kökü (EMU-05/06) çoğu "yetki duvarı" raporunun kaynağı |
| C (persona) | 0 | 0 | 3 | Yüzey doğruydu; beklenti üründe yok ya da yanlış yüzeyde arandı |

En ağır bulgu emülatörden değil üründen: **satın alma/`pay` dahil 13 ekonomi
noktası, gerçek `Database.execute` sözleşmesiyle `rowcount` çökmesi yaşıyor
(EMU-07, A/sev-1)** — emülatördeki sessiz `AttributeError` birebir gerçekti ve
`pay`'de para gönderenin bakiyesinden düşülüp alıcıya hiç yazılmadan kayboluyor.

---

## 1) Bulgu tablosu

| ID | Persona + senaryo | Sınıf | Şiddet | Kanıt (dosya:satır) | Minimal fix |
|---|---|---|---|---|---|
| EMU-01 | P1/S1 DM `f.help` → 12× "Sunucu Gerekli" + yardım | A | 2 | `main.py:465` MyHelp (`verify_checks` override yok) → `send_bot_help main.py:535-541` `filter_commands` → discord.py `can_run` komut başına → `Commands/economy.py:626-638` cog_check **yanıt gönderip** False dönüyor (12 ekonomi komutu × 1 embed). Ban dalı `:644-655` de aynı desen. | FIX-EMU-A2: cog_check yan etkisiz; keyed `CommandNotAllowed` fırlat (ayrıntı §2.1). |
| EMU-02 | P4/S2 DM `f.daily` → "Server Required" + "Action could not be performed" çift hata | A | 2 | `economy.py:626-638` (gönder+False) → `main.py:1460-1474` ikinci embed `core/command_errors.py:341-346` check_failure (izinleri kontrol et genel metni). `daily`'de `guild_only` yok (`economy.py:1041-1042` yalnız `kumiho_check`); kısıt cog seviyesinde. | FIX-EMU-A2 (aynı kök). Aracı notu: görev metnindeki "guild içinde" ifadesi raporla uyuşmuyor; rapor DM'deki çift hatayı ölçmüş, guild'de cog_check geçer. |
| EMU-03 | P3/P5 `f.help <bilinmeyen>` → `No command called "X" found.` (TR oturumda EN) | A | 2 | `main.py:465-511` MyHelp `command_not_found`/`subcommand_not_found` **override etmiyor**; discord.py `help.py:593` sabit EN string. Oysa `errors.*` anahtarları 4 dilde tam (64'er anahtar, eksik 0 — doğrulandı). Kırılma locale dosyalarında değil, kütüphane varsayılanında. | FIX-EMU-A3: MyHelp'te iki metodu override, yeni `help.command_not_found` anahtarı ×4 dil. |
| EMU-04 | P2/Y3+G7, P5/G5-G8, P4: panel butonları çıplak "yetkiniz yok", gerek/kime yok | A | 2 | `setup.py:139-149` `_GuardedSetupView` yalnız `setup.common.access_denied` basıyor (TR: "Bu paneli kullanma yetkiniz yok."). Aynı çıplaklık: `private_voice.py:129,147`, `forms.py:344-345`, `giveaways.py:679-683,828`. Karşı örnek ürünün kendi merkezî yolu: `command_errors.py:287-302` yetkiyi adıyla + "yöneticiden iste" diyor. | FIX-EMU-A4: ret metnine gereken yetki/rol + kime sorulacağı satırı (×4 dil), tüm panel guard'larında ortak helper. |
| EMU-05 | P2 "sunucu sahibi" + P4 "English Admin" + P5 etkinlik yöneticisi panelde yetkisiz | B | 2 | `emu/engine.py:40-45` `_PERSONA_MEMBERS`'ta p1–p5 anahtarı yok → bilinmeyen persona `uye` şablonu alıyor (`engine.py:191-196`): yalnız send/view perms (`fixtures.py:153-155`), `owner_id=KURUCU_ID` (`fixtures.py:186`) değil. Ürün doğru: sahipleme `setup.py:64-68` + `core/checks.py:131-133,181-182`. **Gerçek Discord'da sahip bunu görmez** (owner her zaman administrator + id eşleşmesi). | HARNESS-V6-1: p2→kurucu, p3→moderator, p4→kurucu/admin, p5→özel yetki şablonu. |
| EMU-06 | P3 purge/warn/modpanel, P4 setup: hep sentetik yetki reddi | B | 2 | `emu/engine.py:47-59,683,698-708`: üye-id'li her persona, `_PRIVILEGED` komutlarda callback/check koşulmadan uydurma `MissingPermissions` embed'i alıyor. Ürün kapıları farklı: purge `moderation.py:811-812` (kumiho owner + bot manage_messages). İsimlendirilen yetki (`Mesajları Yönet`) emülatörün etiketi (`engine.py:55`), ürünün değil. | HARNESS-V6-1: sentetik yol kaldırılsın, gerçek kontroller persona yetkisiyle koşsun. |
| EMU-07 | P5/G3 satın alma onayı sessiz çöküyor, envanter boş; P5/G4 pay onaysız | **A** | **1** | `core/database.py:586-592` `execute()` **None dönüyor** (return yok); `Commands/economy.py` 13 noktada `res.rowcount` okuyor: `:594 execute_buy, :619 execute_sell, :944 deposit, :1013 withdraw, :1718 slots, :1838 gamble, :1913 roulette, :1994 blackjack, :2303 scratch, :2429/:2448/:2473 rob, :2523 pay`. Emülatörün FakeDB'si (`fixtures.py:67-68`) aynı None'u sadakatle döndürüyor; testler maskeliyor (`tests/test_econ_panel_ux.py:41` mock rowcount=1). Etki: UPDATE commit ediliyor, sonra crash — pay'de gönderen düşülüyor (`:2519-2522`), alıcıya yazma (`:2535`) hiç koşmuyor; buy'da bakiye düşüyor, eşya verilmiyor (`:590-600`). | FIX-EMU-A1: `Database.execute` cursor.rowcount taşıyan nesne dönsün (çağıranların çoğu dönüşü yok sayıyor, güvenli); gerçek sözleşmeyle test. |
| EMU-08 | P1/G1 + P4/G1 tur "Sonraki" Eğlence/Ekonomi'de döngü; "Örnekle Dene" ölü uç | B | 2 | Ürün doğru: `core/onboarding.py:158-163` `next_category` doğrusal, `_advance:480-497` yeni kategori view'ı, `_retire:499-506` eski view'ı stop+disable. Emülatör: kontrol id'leri kategori bağımsız sabit (`engine.py:247-249` hep `tur:next`), `session.controls` üzerine yazıyor (`:321`), `_handle_button:770-793` stopped/disabled kontrol etmiyor, `FakeInteraction.message` hep taze sahte (`fakes.py:83`) — durdurulmuş eski view tekrar çağrılabiliyor. Try: ürün `_try_demo onboarding.py:470-478` view'sız ephemeral önizleme gönderir, ana panel Discord'da canlı kalır; emülatör tek-mesaj modelinde persona ana panele dönemiyor. | HARNESS-V6-3: kontroller mesaja/view örneğine bağlı; stopped view çağrılamaz; ephemeral ayrı mesaj. |
| EMU-09 | P1/G1 + P4/G1 "🎉 Tur tamam! Tüm kategorileri gördün" (görülmemiş kategorilerle) | A | 3 | `onboarding.py:482-488` son kategoriden bitirince koşulsuz `build_tour_done_embed`; metin `locales/tr.json:606` / `en.json:607`. | FIX-EMU-A5b: metin nötr ("Turu bitirdin") ya da görülenler izlensin. |
| EMU-10 | P1/G2 rank, P1/G10 userinfo, P5 daily/wallet/pay/suggest/giveaway/log-set/ticket-setup stub ya da panel tekrarı | B | 2 | `emu/engine.py:555-572` callback'i konumsal argümanla çağırıyor, TypeError'da argümansız tekrar; çıktı yoksa stub (`:745-750`). `_convert_args:519-543` yalnız üye adı çözüyor. Ürün gerçekleri: rank kart `leveling.py:854-893`, userinfo `utils.py:298`, daily `economy.py:1041-1077`, suggest metin yolu `suggestions.py:322,354,373-381` (kanal kurulu değilse *farklı* hata), giveaway `list giveaways.py:582-617` / `start:355-414`, `log set` `settings.py:85-101` (onay embed'i var), `ticket setup` `tickets.py:898-903`. Hepsi emülatörde dispatch/converter'a takıldı. | HARNESS-V6-2: gerçek `process_commands` dispatch'i; stub yalnız gerçekten koşulamayana. |
| EMU-11 | P1/G2 "Rank Kartım/XP Durumum" tıklama → TypeError; HEX modal reddi | B | 3 | `leveling.py:611-620` `_fetch_rank_data` INSERT OR IGNORE sonrası `profile["xp"]` — FakeDB `fetchone` hep None (`fixtures.py:61-62`). Modal: ürün `#FF5733` kabul ediyor (`leveling.py:176-184,1665-1671`); emülatör alan anahtarı eşleyemedi (`engine.py:864-881`), persona da bunu raporunda not etmiş. | HARNESS-V6-2/4: durumlu FakeDB; modal alan anahtarları state'te. |
| EMU-12 | P5/G3 dükkân select'inde fiyat görünmüyor | B | 3 | Ürün fiyatı description'a koyuyor: `economy.py:433-436`. Emülatör options'u yalnız label+value geçiriyor (`engine.py:296-299`), description düşüyor. | HARNESS-V6-3: description/emoji passthrough. |
| EMU-13 | P1/G13+S3, P3/S5: `f.hepl` → öneri yok, yalnız genel embed | B | 2 | Ürün **öneri üretiyor**: `main.py:1237-1254` difflib (cutoff 0.6) + `:1391-1437` öneri embed'i + Dene butonu; yakın eşleşme yoksa `:1453` yerelleştirilmiş düz metin. Emülatör `engine.py:686-696` bu yolu atlayıp doğrudan `build_error_message` basıyor. | HARNESS-V6-4: bilinmeyen komut `main._handle_command_error`'dan geçsin. |
| EMU-14 | P2/Y4, P3, P4/Y4: ❓ Yardım butonu yardım açmıyor, kullanım metni tekrarlıyor | A | 3 | Tasarım: `core/command_errors.py:132-141` buton yalnız `help_text` (örnek kullanım) gönderiyor; etiket ❓ Yardım (`:117`). Beklentiyle etiket uyumsuz. | FIX-EMU-A5a: buton MyHelp landing açsın ya da etiket "Örnek kullanım" olsun. |
| EMU-15 | P2/Y4, P3: `f.help modpanel` sayfası yetki şartını söylemiyor | A | 3 | `main.py:638-668` `send_command_help` yalnız özet+sözdizimi basıyor; izin bilgisi yok. Hatanın kendisi doğru yönlendiriyor (`command_errors.py:287-302`), detay sayfası düşürüyor. | FIX-EMU-A5a: komutta MissingPermissions/default_permissions varsa tek satır yetki notu. |
| EMU-16 | P2/G12, P4/G12 dil onayı çift satır çelişkili; panelde DE/FR yok | A | 3 | Çift satır kasıtlı ürün deseni: `language.py:378-380` yeni dilin onayının yanına **önceki dilin** onayını da ekliyor (`CONFIRM_LINES :36-39`) ama etiketsiz — okuyana çelişki görünüyor. Ayrıca dil paneli butonları yalnız TR/EN (`language.py:33-34` SUPPORTED), oysa katalog 4 dil. | FIX-EMU-A5b: tek satır (yeni dilde) ya da ikinci satır "önceki:" etiketi; DE/FR butonları ekle. |
| EMU-17 | P2/G12: İngilizce seçtikten sonra `f.ping` hâlâ Türkçe | B | 3 | Ürün zinciri doğru: kullanıcı > guild (`core/i18n_store.py:155-173`), ping `utils.py:61-96` üzerinden çözüyor. Emülatör her `act` başında tercihi sıfırlıyor: `engine.py:920` → `_set_session_locale:162-180` (kullanıcı dilini oturum diline geri yazıyor). | HARNESS-V6-4: locale tohumu yalnız session açılışında. |
| EMU-18 | P1/S4 `@Kumiho f.help` ve prefixsiz metin → sessizlik | A | 3 | Ürün: `main.py:922-927` `command_prefix="f."` tek başına (when_mentioned yok); `on_message:1686-1694` yalnız `process_commands`. Emülatör de aynı kapıya sahip (`engine.py:669`) ve state bot mention'ı vermiyor. Gerçek Discord'da da mention-prefix çalışmaz — sıfır-bilgi kullanıcının en doğal denemesi yanıtsız. | FIX-EMU-A5a (ürün kararı): `when_mentioned_or("f.")`; HARNESS-V6-4: mention act tipi. |
| EMU-19 | P3/S5 mesaj düzenleme + `> f.ping` reply taklidi ölçülemedi | C+B | 3 | Ürün gerçeği: edit komutu tekrar çalıştırmaz (edit'te `process_commands` yok, `main.py:1686-1694`); gerçek reply ile gönderilen "f.ping" metni çalışırdı ama literal `>` işareti Discord'da da komut değildir. Emülatörde edit/reply act tipi yok (`engine.py:924-936`). Persona doğru not etmiş: ölçülemedi. | HARNESS-V6-4: edit/reply act tipleri (edit=no-op pin'i için). |
| EMU-20 | P2/G7, P5/G7 TR oturumda ticket yardım açıklaması İngilizce | A | 3 | `tickets.py:874` slash açıklaması `ticket.cmd_group_description` yerelleştirilmiş ama docstring `:878` EN ("Opens the support ticket setup panel."); `cmd.ticket.help` anahtarı 4 dilde de **yok** (doğrulandı) → help fallback'i `main.py:642-646` docstring'i basıyor. | FIX-EMU-A5b: `cmd.ticket.help` ×4 dil + docstring'li ama anahtarsız komutlar için sistematik tarama. |
| EMU-21 | P3/Y1 "belirli mesajdan itibaren 20 sil" yolu yok | C | 3 | Ürün: `moderation.py:816-854` yalnız miktar + önizleme + onay; başlangıç mesajı parametresi hiç yok. Yüzey de vaat etmiyor. (Yetki duvarı kısmı EMU-06/B; ürün kapısı `moderation.py:811-812`.) | Özellik kartı adayı (istenirse): purge'e başlangıç mesajı. Kusur değil. |
| EMU-22 | P3/Y5 "bu hafta" filtresi yok; Y2 panel geçmiş/Geri Al yok | C+B | 3 | **Üçü de üründe var** (NEXT-B, R5 sonrası): dönem filtresi `moderation.py:1933-1959` + `"bu hafta"->7` parser `:2040`; panel Geçmiş butonu `:2623,2725-2727`; warn Geri Al `:1092-1131` + vaadi `locales/tr.json:2599`. Persona `f.dblog`'u kullandı (`db_settings.py:300-301`, dönem parametresi yok, tür zorunlu) ve modpanel/warn EMU-06 sentetik kapısına takıldı. Kalan küçük A: tur moderasyon listesi (`onboarding.py:139-144`) bu yüzeyleri anmıyor. | Keşfedilebilirlik notu FIX-EMU-A5b'ye; asıl düzeltme HARNESS-V6-1/2. E5-B2/B3/B6 kapanışı §2.7. |
| EMU-23 | P3 adım 14: `/modpanel`, `/purge` düz metin → sessizlik | C+B | 3 | Gerçek Discord slash'ı mesaj metni değildir; hybrid komutlar slash UI'dan çalışır. Emülatörde slash act tipi yok. Küçük A notu: tur kayıtları tutarsız (`f.modpanel` vs `/purge`, `onboarding.py:140-143`). | HARNESS-V6-4 slash act; FIX-EMU-A5b tur kayıtlarında prefix önceliği. |
| EMU-24 | P3 adım 3: modpanel yardım kategori listesinde görünmüyor | C | 3 | `filter_commands` izinli komutları listeliyor (discord.py `verify_checks` varsayılanı True; MyHelp `main.py:468-480` değiştirmiyor) — yetkisiz üye listede görmez tasarım. Ad, tur ve hata/hint yollarından bulunabiliyor (persona da öyle buldu). | Karar notu: liste davranışı korunabilir; istenirse FIX-EMU-A5a'da "yetki gerekir" rozetli gizli kayıt. |
| EMU-25 | P2 ticket seçim menülerinde seçenek yok; P5 oda select'leri boş | B | 3 | Ticket seçimleri Discord-native `ChannelSelect`/`RoleSelect` (`setup.py:567-569`); emülatör yalnız UserSelect/MemberSelect seçeneklerini dolduruyor (`engine.py:300-306`), Channel/Role için options boş kalıyor. Oda paneli de aynı aileden. Yetki duvarı kısmı EMU-04/05. | HARNESS-V6-3: native select'leri fake guild rol/kanallarıyla doldur. |

---

## 2) Özel doğrulamalar (görev maddeleri 1–7)

### 2.1 S1 DM `f.help` spam'i — kök katman: help landing değil, ekonomi cog_check'in yan etkisi

Zincir: `f.help` → `MyHelp.send_bot_help` (`main.py:516-552`) her cog için
`filter_commands` çağırıyor (`:536`). discord.py'nin `filter_commands`'ı,
`verify_checks` True iken komut başına `can_run` koşuyor; `can_run` da cog'un
`cog_check`'ini çağırıyor. `EconomyCog.cog_check` DM'de **her çağrıda bir
"Sunucu Gerekli" embed'i gönderip** False dönüyor (`economy.py:626-638`).
12 ekonomi komutu = 12 embed; landing en sonda basılıyor. Ban dalı da aynı
şekilde gönderiyor (`:644-655`) — yani guild'de banlı kullanıcı da yardım
açarken komut başına ban embed'i alırdı. `on_message` katmanı suçsuz.

**Beklenen fix tasarımı (FIX-EMU-A2):**
1. `Commands/economy.py` `cog_check`: `respond()` kaldırılsın; DM dalı
   `raise CommandNotAllowed(key="economy.cog_guild_required_body")`,
   ban dalı `CommandNotAllowed(key="economy.cog_banned_body")` fırlatsın.
   `can_run` CheckFailure'ı yutup False döner → filtre yan etkisiz olur.
2. `core/command_errors.py:254-259`: `_keyed_body` deseninin başlık kardeşi —
   anahtar `_body` ile bitip `_title` karşılığı varsa onu kullansın. Başlık
   anahtarları zaten var (`economy.cog_guild_required_title`, 4 dilde).
   Böylece gerçek DM çağrısı **tek** kesin embed alır (davet butonu
   `HelpPagesView`'da zaten var: `main.py:345-352`).
3. İsteğe bağlı ürün kararı: `MyHelp`'e `verify_checks=None` — DM'de filtre
   hiç koşmaz, ekonomi kategorisi de listelenir (P1'in "Gelişim ve Ekonomi
   yok" notu). 1+2 tek başına spam'i bitirir; kategori görünürlüğü ayrı karar.

### 2.2 "No command called X found." — locale dosyaları tam, kırılma kütüphane varsayılanında

`core/command_errors` ve `errors.command_not_found` (`main.py:1453`) 4 dilde
yerelleştirilmiş; `errors.*` anahtar paritesi ölçüldü: tr=en=de=fr=64, eksik 0.
Sızıntı yolu farklı: `f.help <bilinmeyen>` → `MyHelp.command_callback`
(`main.py:482-511`) → discord.py `DefaultHelpCommand.command_not_found`
override edilmediği için kütüphanenin sabit EN metnini basıyor
(`help.py:593`, yerelde 2.7.1 ile doğrulandı). Aynı şekilde
`subcommand_not_found` da EN. `f.help seviye` (P5) de bu yol: "seviye" komut
değil kategori anahtarı; ürün HELP'te kategori adı aramayı desteklemiyor —
hata metni yerelleşince bu da anlaşılır olur.

### 2.3 P4 `f.daily` çift hatası — ürün kusuru (A), fixture değil

Rapor DM'dedir (görev metnindeki "guild içinde" ifadesi hatalı aktarım).
`daily`'de `@commands.guild_only()` yok (`economy.py:1041-1042`); kısıt
cog seviyesinde ve **gönder+False** deseni çift hatayı üretiyor: cog_check
kesin embed (`economy.py:632-633`) + merkezî handler'ın genel
check_failure embed'i ("izinlerinizi kontrol edin", `command_errors.py:341-346`;
DM'de sorun izin değil). Emülatör bunu sadakatle üretiyor
(`emu/engine.py:614-625,717-721` gerçek cog_check + `_error_output`).
Çözüm FIX-EMU-A2 ile aynı kart.

### 2.4 P2 sahibi panel reddi — fixture (B); gerçek sahip görmez

`_setup_interaction_allowed` (`setup.py:56-73`): administrator **veya**
`user.id == guild.owner_id` **veya** DB özel rolü. Merkezî yol da aynı
(`core/checks.py:131-133` sahip bypass, `:181-182` admin). Emülatörde p2,
uye şablonuyla geldiği için üçü de tutmadı (EMU-05). Gerçek Discord'da
sunucu sahibinin `guild_permissions.administrator`'ı zaten True'dur ve
id eşleşmesi de geçer — panel açılır. Ret metninin çıplaklığı ise ayrı gerçek
kusur (EMU-04/A).

### 2.5 P5 suggest döngüsü + rank düz metni — ikisi de emülatör stub'ı (B)

- Suggest: ürün `suggest(ctx, *, text=None)` (`suggestions.py:315-354`);
  metin varsa `_submit_suggestion` (`:365-381`) kanal kurulu değilse bunu
  **ayrıca** söylüyor. Emülatör keyword-only argümanı konumsal geçemeyip
  argümansız fallback'e düştüğü için (`emu/engine.py:568-571`) her deneme
  "metinsiz" kullanım kartına döndü — döngü emülatörün.
- Rank/daily/wallet/userinfo: gerçek callback'ler var (EMU-10 kanıtları);
  stub embed, emülatörün TypeError yutması + boş-çıktı stub'ının (`:745-750`)
  eseri. **İstisna:** pay'in alan-ayırt etmeyen tek hata metni ürün gerçeği
  (`economy.py:2492-2502` tek koşul) ama asıl pay kusuru EMU-07'deki
  rowcount çökmesi (A/sev-1); `f.pay uye 10` stub'ı B.

### 2.6 @mention ile `f.help` — ürün gerçekten böyle (A/sev-3)

`command_prefix="f."` (`main.py:922-927`), `when_mentioned_or` yok; düz
`on_message` yalnız `process_commands` (`:1686-1694`). Yani gerçek Discord'da
da `@Kumiho f.help` yanıtsız kalır, tur açılmaz. Emülatör aynı kapıyı
kopyalıyor (`engine.py:669`) ama bot id/mention state'te olmadığı için bu
deneme emülatörde ayrıca doğrulanamazdı (harness notu). Sınıf: ürün tasarım
tercihi + sessizlik; sev-3 (bot her yüzeyde `f.` prefix'ini gösteriyor,
slash da var).

### 2.7 P3 purge + "bu hafta" + panel geçmiş — EVAL-R5 B kalemleriyle ilişki

- **Purge yetki reddi (B):** emülatör sentetik `manage_messages` etiketi
  (`engine.py:55`, EMU-06). Ürün kapısı `kumiho_check("owner")`
  (`moderation.py:811`) = sahibi/admin/özel rol; yani gerçek bir moderatör
  rolü de varsayılan DB ataması yoksa bu kapıya takılır — kapı tasarımı
  kasıtlı, mesaj emülatörün.
- **"Bu hafta" filtresi: ürününde VAR** (`moderation.py:1955` kullanım,
  `:2040` parser). E5-B2, R5 kapanışından sonra NEXT-B ile çözülmüş. Persona
  `f.dblog` yüzeyine gitti (`db_settings.py:300-301` — dönem penceresi
  olmayan, tür-zorunlu eski komut). Kalan: keşfedilebilirlik (EMU-22).
- **Panel geçmiş butonu: ürününde VAR** (`moderation.py:2623,2725-2727`).
  E5-B3 çözülmüş. Persona modpaneli EMU-06 yüzünden açamadı.
- **Warn Geri Al: ürününde VAR** (`moderation.py:1092-1131`; `keyed` undo
  deseni). E5-B6 çözülmüş. Persona adı yardımdan tahmin etti
  (`unwarn/warnings/warnlar` — üründe karşılığı `clearwarn`, `:1225-1232`),
  warn'ın kendisi de EMU-06'ya takıldı.

Özet: R5'in üç B kalemi de ürün tarafında kapanmış; EMU-P3'teki tekrarları
yüzey/emülatör kaynaklı, ürün regresyonu değil.

---

## 3) Kök nedenler

1. **`Database.execute` sözleşme sürüklenmesi (EMU-07).** Oracle katmanına
   geçişte `execute` sessizce None-döner hale gelmiş; ekonomi kodu eski
   cursor sözleşmesini (`res.rowcount`) 13 noktada kullanmaya devam ediyor.
   Birim testler mock'larla sözleşmeyi maskeliyor. En tehlikeli yanı mutation
   commit edildikten *sonra* çökmesi: yarı-tamamlanmış para hareketleri.
2. **Cog_check yan etkisi (EMU-01/02).** Check fonksiyonları sorgulanmak
   için de çağrılıyor (`can_run`/`filter_commands`); içlerinde mesaj gönderen
   bir check, her sorguda spam üretir. Check'ler saf olmalı, hata keyed
   exception ile taşınmalı (üründe desen zaten var: `core/checks.py:12-32`).
3. **Emülatör persona modeli gerçekte yok (EMU-05/06/10/13/17/25).**
   p1–p5 kimlikleri şablona bağlanmamış; dispatch konumsal callback çağrısı;
   sentetik yetki yolu; her act'te locale sıfırlama. Persona raporlarının
   "yetki duvarı" ve "stub" temalarının çoğu bu kökten.
4. **Panel guard metinleri merkezî hata dilini öğrenmemiş (EMU-04).**
   Komut kapıları örnek (`command_errors`); view `interaction_check`'leri
   aynı yönlendirmeyi taşımıyor.
5. **Kütüphane varsayılanlarının yerelleştirilmemesi (EMU-03).** Help'in
   "bulunamadı" metni katalog dışından geliyor; katalog paritesi bu yolu
   görmüyor.

---

## 4) FIXLIST-EMU (dosya-gruplu, paralel kartlar)

### Ürün kartları

**FIX-EMU-A1 — `Database.execute` rowcount sözleşmesi (A/sev-1, önce bu)**
- Dosyalar: `core/database.py:586-592` (cursor.rowcount'u commit öncesi yakalayıp
  dönen nesneye koy), doğrulama için `Commands/economy.py` 13 nokta,
  `tests/test_econ_panel_ux.py` gerçek-sözleşme testi (mock rowcount yerine
  gerçek `Database.execute`'in dönüşünü pinle).
- Kabul: pay/buy/sell/deposit/withdraw/gamble/slots/roulette/blackjack/scratch/
  rob yollarında AttributeError yok; yetersiz bakiye dalları aynen çalışıyor;
  dönüşü yok sayan diğer çağıranlarda regresyon yok (tam suite).

**FIX-EMU-A2 — Economy cog_check yan etkisiz + çift hata giderimi (A/sev-2)**
- Dosyalar: `Commands/economy.py:626-655`, `core/command_errors.py:223-259`
  (keyed başlık türetme). Anahtarlar mevcut (4 dil).
- Kabul: DM `f.daily` tek kesin embed; DM `f.help` spam'siz landing;
  banlı kullanıcı guild yardımında komut başına embed almıyor.

**FIX-EMU-A3 — Help bulunamadı metinlerinin yerelleştirilmesi (A/sev-2)**
- Dosyalar: `main.py` MyHelp override'ları, `locales/{tr,en,de,fr}.json`
  (`help.command_not_found`, `help.subcommand_not_found`).
- Kabul: TR/DE/FR oturumlarda `f.help <yok>` ve grup-altkomut hataları ilgili
  dilde.

**FIX-EMU-A4 — Panel yetki retlerine yönlendirme (A/sev-2)**
- Dosyalar: `Commands/administration/setup.py:139-149` ortak helper +
  `private_voice.py:120-147`, `forms.py:329-345`, `giveaways.py:144-154,667-683`
  guard'ları; `locales/*.json` gereken-yetki satırları.
- Kabul: her ret, gereken yetkiyi/rolü ve "sahip/yöneticiden iste" yolunu
  söylüyor; komut kapısı diliyle aynı.

**FIX-EMU-A5a — Yardım yüzeyleri (A/sev-3 demet)**
- Dosyalar: `core/command_errors.py:102-141` (buton etiketi/davranışı),
  `main.py:638-668` (detayda yetki satırı), `main.py:922-927` (mention prefix
  kararı — ürün onayı gerekir).
- Kabul: ❓ Yardım ya paneli açıyor ya adı vaadini taşıyor; `f.help modpanel`
  yetki şartını basıyor.

**FIX-EMU-A5b — Metin düzeltmeleri (A/sev-3 demet)**
- Dosyalar: `core/onboarding.py:482-488` (tur kapanış metni) + `:139-144`
  (prefix-öncelikli kayıtlar, kayit/history anması), `Commands/administration/language.py:33-39,378-380`
  (onay satırı + DE/FR butonları), `Commands/tickets.py:878` + `locales/*.json`
  (`cmd.ticket.help` ×4 ve anahtarsız-docstring taraması).
- Kabul: tur kapanışı abartmıyor; dil onayı tek ya da etiketli; ticket yardımı TR'de TR.

### Harness kartları (emülatör — §5 ile birlikte)

**HARNESS-EMU-1 — Persona üyelikleri + sentetik yetki yolunun kaldırılması**
**HARNESS-EMU-2 — Gerçek dispatch (process_commands) + tip-faithful converter**
**HARNESS-EMU-3 — Mesaj-bağlı kontroller, native select seçenekleri, modal anahtarları**
**HARNESS-EMU-4 — Durumlu FakeDB, öneri yolu, locale kalıcılığı, slash/edit/reply/mention act'leri**

---

## 5) Harness-v6 notları (B sınıfı için emülatör tarafında yapılacaklar)

1. **Persona→üye eşlemesi** (`emu/engine.py:40-45,183-200`): `p1`→uye,
   `p2`→kurucu (`fixtures.py:167-169`, owner_id eşleşmeli), `p3`→moderator
   (`:170`, mod_perms), `p4`→kurucu ya da administrator yetkili yeni şablon,
   `p5`→manage_guild/manage_channels'lı etkinlik şablonu. Aksi hâlde her
   "yetki duvarı" bulgusu artefakt üretmeye devam eder.
2. **Sentetik `_PRIVILEGED` yolu silinsin** (`engine.py:47-59,683,698-708`):
   komutlar gerçek check zinciriyle koşsun; persona yetkisi zaten (1)'de doğru.
3. **Dispatch:** konumsal callback çağrısı (`:555-572`) yerine bot'un
   `get_context`+`process_commands` yolu; grup/alt-komut yönlendirmesi,
   keyword-only ve opsiyonel parametreler, Member/Channel/int dönüşümleri
   discord.py converter'larından geçsin. Stub (`:745-750`) yalnız gerçek
   koşulamayanlarda ve transcript'te işaretli kalsın. Bu tek değişiklik
   EMU-10/11/25'in çoğunu, P2 `log set` sessizliğini ve P5 giveaway
   liste/panel şaşkınlığını giderir.
4. **Kontroller mesaj-bağlı olsun** (`:247-323,770-845`): aynı generic id'yi
   taşıyan iki view'da en güncel *ve mesajı canlı* olan kazansın;
   `view.is_stopped()`/disabled çocuk çağrılamasın (Discord davranışı).
   Ephemeral yanıtlar ana mesajı ezmesin. Select options description+emoji
   taşısın (`:296-299`); ChannelSelect/RoleSelect seçenekleri fake guild'den
   doldurulsun.
5. **Durumlu FakeDB** (`fixtures.py:32-76`): `execute` FIX-EMU-A1 sonrası
   gerçek sözleşmeyi (rowcount'lu dönüş) taklit etsin; INSERT OR IGNORE +
   fetchone roundtrip'i çalışsın (rank paneli EMU-11). Buton callback
   exception'ları sessiz `act hatasi` yerine transcript'te +
   state'te görünür hata olarak kalsın — ama EMU-07 dersi: bu, ürün hatası
   olabilir; harness "maskeleme yok" ilkesini korusun.
6. **Öneri yolu:** bilinmeyen komut `main._handle_command_error` üzerinden
   gitsin (`_send_command_suggestion` dahil) — EMU-13.
7. **Locale kalıcılığı:** `_set_session_locale` yalnız açılışta (`:920` act
   başından kaldır); panel tercihleri sonraki act'lerde yaşasın — EMU-17.
8. **Act tipleri:** slash interaction, mesaj edit (ürün=no-op pin'i), reply
   (meta veriyle), bot mention (`<@id> f.help`) tipleri eklensin; state'te
   bot üye id'si/mention görünsün — EMU-18/19/23.
9. **Modal alan anahtarları** state'teki modal tanımında görünsün
   (custom_id ya da alan sırası etiketiyle) — EMU-11.

---

## 6) Kapanış kararı

- **A/sev-1 = 1** (EMU-07) → bu, emülatör dalgasının ürüne en pahalı hediyesi;
  FIX-EMU-A1 ship öncesi kapanmalı.
- **A/sev-2 = 3 kart kökü** (EMU-01/02 tek kart, EMU-03, EMU-04) → FIX-EMU-A2/A3/A4.
- EMU-P3'ün R5'ten taşıdığı üç kalem (dönem filtresi, panel geçmiş, warn
  Geri Al) **üründe çözülmüş durumda**; tekrar görünmesi harness kaynaklı.
- Persona "yetki duvarı" teması büyük ölçüde EMU-05/06 artefaktı; gerçek
  ürün payı, ret metinlerinin yönlendirmesizliği (EMU-04).
