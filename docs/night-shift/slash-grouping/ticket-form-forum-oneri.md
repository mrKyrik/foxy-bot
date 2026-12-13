# GRUP-5: ticket + form + forum + öneri slash gruplama önerisi

Kapsam: `Commands/tickets.py`, `Commands/forms.py`, `Commands/forums.py`,
`Commands/suggestions.py`. Bu belge bir **araştırma/öneri** belgesidir;
ürün kodu değişikliği yoktur. Sayımlar koddan (AST taraması + sahte botla
runtime kaydı) alınmıştır, tahmin değildir.

## 1. Mevcut envanter

### 1.1 Sayım yöntemi ve tanımlar

- **Kayıt**: tek bir `@commands.hybrid_group` / `@commands.hybrid_command` /
  `@<grup>.command(...)` dekoratörlü handler.
- **Üst slash slotu**: Discord ağacındaki üst-düzey komut. Global 100
  limiti (ve bu repodaki guild taşmasına düşme düzeni) yalnızca bunları
  sayar; `hybrid_group` bir köktür, alt komutları ek slot tüketmez.
  `with_app_command=False` olanlar slash metninde hiç görünmez.
- **Alt komut (sub)**: bir grubun altındaki slash yaprağı.
- **Prefix girişi**: `f.` önekiyle çalışan yol (`main.py` prefix `f.`).
  Hibrit kayıtların tamamı prefix'te de çalışır.

Sayım: AST ile 4 dosyadaki tüm komut dekoratörleri çıkarıldı; ardından 4 cog
sahte `commands.Bot`'a yüklenip ağaç runtime'da doğrulandı. İkisi de aynı
sonucu verdi: **7 üst slash slotu**, prefix'te (yardım komutu hariç) **21
giriş**.

### 1.2 Dosya dosya envanter

| Dosya | Satır | Kayıt | Üst slash slotu | Alt komut | Prefix-only | Toplam prefix girişi | Alias |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Commands/tickets.py` | 815 | 4 | 1 (`/ticket`) | 3 (`setup`, `add`, `remove`) | 0 | 4 | 1 (`bilet`) |
| `Commands/forms.py` | 952 | 4 | 4 (`/form`, `/form_olustur`, `/form_sil`, `/form_mesaji_gonder`) | 0 | 0 | 4 | 2 (`basvuru`, `app`) |
| `Commands/forums.py` | 257 | 7 | 1 (`/forum`) | 3 (`olustur`, `mesaj`, `sil`) | 3 (`forum_olustur`, `forum_mesaj`, `forum_sil`) | 7 | 6 |
| `Commands/suggestions.py` | 415 | 6 | 1 (`/suggest`) | 5 (`gonder`, `channel`, `approve`, `deny`, `consider`) | 0 | 6 | 1 (`oneri`) |
| **Toplam** | 2439 | **21** | **7** | **11** | **3** | **21** | **10** |

Slash'ta görünen toplam düğüm: 7 kök + 11 alt komut = **18**. Prefix-only
3 kayıt slash'a hiç yansımaz; 18 + 3 = 21 kaydın tamamı prefix'te çalışır.
Dört dosyada da düz `@commands.command` yoktur; tamamı hibrit
(gruba bağlı alt komutlar slash'ta alt komut, prefix'te grup altı yol).

### 1.3 Komut komut döküm

| # | Komut (slash) | Prefix karşılığı | Yetki | Cooldown | Parametre / autocomplete |
|---|---|---|---|---|---|
| 1 | `/ticket` (grup callback, panel) | `f.ticket` | `kumiho_check("owner")` | yok | parametresiz, `TicketSetupView` |
| 2 | `/ticket setup` | `f.ticket setup` | owner | yok | parametresiz (kanal = mevcut kanal) |
| 3 | `/ticket add` | `f.ticket add <@üye>` | owner + handler içi sahip/ekip denetimi | yok | `member` (native üye seçici) |
| 4 | `/ticket remove` | `f.ticket remove <@üye>` | owner + handler içi sahip/ekip denetimi | yok | `member` |
| 5 | `/form` (grup callback, panel) | `f.form` | `default_access="owner"` | yok | parametresiz, `FormSetupView` |
| 6 | `/form_olustur` | `f.form_olustur` | owner | yok | 11 parametre (`form_id`, `baslik`, `form_turu` choice, `soru_1..5`, `hedef_kanal`, `hedef_roller`, `yayin_kanali`) |
| 7 | `/form_sil` | `f.form_sil <id>` | owner | yok | `form_id` + autocomplete |
| 8 | `/form_mesaji_gonder` | `f.form_mesaji_gonder <id>` | owner | yok | `form_id` + autocomplete |
| 9 | `/forum` (grup callback, panel) | `f.forum` | owner | yok | parametresiz, `ForumSetupView` |
| 10 | `/forum olustur` | `f.forum olustur <ad>` | owner | yok | `isim` |
| 11 | `/forum mesaj` | `f.forum mesaj <#forum> "başlık" <içerik>` | owner | yok | `forum` seçici + `baslik` + `icerik` |
| 12 | `/forum sil` | `f.forum sil <#forum>` | owner | yok | `forum` seçici |
| 13 | (slash yok) | `f.forum_olustur` | owner | yok | `with_app_command=False`, alias: `forumkur`, `createforum` |
| 14 | (slash yok) | `f.forum_mesaj` | owner | yok | alias: `forum_post`, `forumpost` |
| 15 | (slash yok) | `f.forum_sil` | owner | yok | alias: `forumkapat`, `deleteforum` |
| 16 | `/suggest` (grup callback) | `f.suggest <metin>` | grupta check yok; metinsiz yolda `manage_guild` paneli | **1 / 5 sn, kullanıcı başına** (alanda tek cooldown) | `text` |
| 17 | `/suggest gonder` | `f.suggest <metin>` (callback üzerinden) | check yok (herkes) | grup cooldown'ı | `metin` (serbest metin) |
| 18 | `/suggest channel` | `f.suggest channel <#kanal>` | owner | yok | `channel` seçici |
| 19 | `/suggest approve` | `f.suggest approve <id> [not]` | owner | yok | `suggestion_id` + autocomplete, `reason` |
| 20 | `/suggest deny` | `f.suggest deny <id> [not]` | owner | yok | `suggestion_id` + autocomplete, `reason` |
| 21 | `/suggest consider` | `f.suggest consider <id> [not]` | owner | yok | `suggestion_id` + autocomplete, `reason` |

Kendi içinde kritik gözlem: üç sistem (`ticket`, `forum`, `suggest`) zaten
tek kök altında gruplu. **Gruplu olmayan tek sistem form**: `/form`
callback'inin yanında üç bağımsız üst slash (`/form_olustur`, `/form_sil`,
`/form_mesaji_gonder`) duruyor. Alandaki slot fazlasının tamamı buradan
geliyor.

## 2. Kullanım sıklığı / priorite sınıflandırması

DB'de komut bazlı kullanım istatistiği **yoktur**: repodaki tek komut
tablosu `bot_commands_registry`, açılışta `main.py`'de silinip komut
ağacından yeniden doldurulan statik bir listedir (sayaç kolonu, kullanım
günlüğü yoktur); `on_app_command_completion` benzeri bir sayaç da yoktur.
Bu yüzden sınıflandırma aşağıdaki kanıtlanabilir proxy'lerle yapılmıştır:

- **Yetki**: herkese açık eylem (gönderme) sık, owner kilitli kurulum nadir.
- **Cooldown**: alanda tek cooldown `/suggest` grubundadır
  (1 komut / 5 sn, kullanıcı başına) — tekrarlı gönderimi beklenen tek yol.
- **Panel/web alternatifi**: grup callback'leri zaten panel açar
  (`TicketSetupView`, `FormSetupView`, `ForumSetupView`,
  `SuggestionSetupView` — panel yolları `Commands/administration/setup.py`);
  `forms.py` ayrıca `web_actions_loop` ile web panelden `summon_form`
  eylemini bekler. Panelden zaten ulaşılabilen iş, slash'ta ikinci bir
  üst slotu hak etmez.
- **Buton/modal akışı slash dışıdır**: bilet açma/kapama
  (`TicketOpenView`, `TicketCloseView`) ve form doldurma
  (`DynamicFormModal`) buton/modal üzerinden çalışır; bunların sıklığı
  slash sınıflandırmasına girmez ve slash kısaltması da gerekmez.
- **Ayar mı eylem mi**: kanal/rol/kategori yazanlar ayar (nadir),
  içeride çalışanlar (üye ekle, öneri oylat, inceleme) eylem/tekrarlı.

Sınıflar: **SIK** = doğrudan slash yolu kalmalı (parametre doldurma hızlı),
**ORTA** = alt komut altında doğrudan parametre, **NADIR** = tek giriş
altında (grup callback paneli ya da aynı kökte seyrek kullanılan alt komut).

| Komut | Sınıf | Gerekçe (proxy) |
|---|---|---|
| `/suggest gonder` (+ prefix callback metin yolu) | SIK | Herkese açık, cooldown'lı, günlük tekrar; serbest metin tek parametre. Panel/modal ek adım olur. |
| `/ticket add` | SIK | Bilet kapalıyken değil bilet *içindeyken* çalışır, üye seçiciyle tek adım; panel turu canlı akışı yavaşlatır. |
| `/ticket remove` | SIK | `add` ile aynı. |
| `/ticket setup` | ORTA | Parametresiz, mevcut kanala panel gönderir; kanal başına bir kez ama tek tık olması değerli. |
| `/form gonder` (mevcut `/form_mesaji_gonder`) | ORTA | Form hazır olunca bir kez yayınlanır; autocomplete'li tek parametre, hedef kanal mevcut kanal. |
| `/forum olustur` | ORTA | Seyrek ama tek parametreli (`isim`); Discord'da da aynı iş kanal menüsündendir, kısaltma olarak kalması yeterli. |
| `/forum mesaj` | ORTA | Forum içi native "gönderi aç" zaten var; slash, başka kanaldan hızlı gönderi için kısaltma. Üst slot hak etmez. |
| `/suggest approve` / `deny` / `consider` | ORTA | Öneri geldikçe tekrarlanan ekip eylemi; autocomplete'li iki parametre hızlı. Üçünü tek `incele` altında toplamak slot kazandırmaz (aşağıda). |
| `/ticket`, `/form`, `/forum`, `/suggest` callback'leri | NADIR | Kurulum panelleri; ayarlar zaten panel/web'de (`TicketSetupView`, `FormSetupView`, `ForumSetupView`, `SuggestionSetupView`). |
| `/form olustur` | NADIR | Kurulum sihirbazı; panelde modal karşılığı var (`FormSetupView` → `FormInitModal`), ayrıca web yolu var. |
| `/form sil` | NADIR | Silme, seyrek ve yıkıcı; autocomplete tek parametreyle güvenli/hızlı. |
| `/forum sil` | NADIR | Yıkıcı kanal silme, seyrek. |
| `/suggest channel` | NADIR | Tek seferlik ayar; panel karşılığı (`SuggestionSetupView` select) zaten var, slash kısayolu aynı kökte kalır. |
| Prefix-only `f.forum_olustur` / `f.forum_mesaj` / `f.forum_sil` | (slash sınıfı miras) | Slash slotu tüketmezler; sınıfı ilgili alt komutla aynıdır, sadece prefix kas hafızasıdır. |

Sınıf sayımı (slash'ta görünen 18 düğüm): **SIK 3, ORTA 7, NADIR 8**.

## 3. Gruplama tasarımı

Öneri, mevcut yapının üzerine tek bir değişikliktir: **form'un üç bağımsız
üst slash'ını `/form` grubunun altına indirmek**. Diğer üç kök zaten
gruplus, dokunulmaz.

Önerilen ağaç:

```
/ticket            (callback panel — mevcut)
/ticket setup      (mevcut)
/ticket add        (mevcut)
/ticket remove     (mevcut)

/form              (callback panel — mevcut)
/form olustur      ← /form_olustur taşındı
/form sil          ← /form_sil taşındı
/form mesaj        ← /form_mesaji_gonder taşındı (isim kısaltması)

/forum             (callback panel — mevcut)
/forum olustur     (mevcut)
/forum mesaj       (mevcut)
/forum sil         (mevcut)

/suggest           (callback — mevcut)
/suggest gonder    (mevcut)
/suggest channel   (mevcut)
/suggest approve   (mevcut)
/suggest deny      (mevcut)
/suggest consider  (mevcut)
```

Prefix uyumluluğu için forumdaki mevcut desen aynen uygulanır: taşınan üç
komut `with_app_command=False` hibrit prefix kısayolu olarak kalır
(`f.form_olustur`, `f.form_sil`, `f.form_mesaji_gonder`), slash ayrı üst
slot açmaz. Forum diliminde bu desen kanıtlıdır (`forums.py` 213-253).
Aynı gövdeler paylaşıldığından bakım yükü artmaz.

Kazanım: **7 → 4 üst slash slotu (−3)**.

### Reddedilen alternatifler

- **Dört sistemi tek köke indirmek** (ör. tek `/panel` ya da tek
  `/destek`): ek −3 slot kazandırır ama reddedildi. (1) Yetki kümeleri
  çakışır: `/suggest gonder` herkese açıkken diğerleri owner kilitlidir;
  tek kök callback'i bu ayrımı bozar. (2) Kullanıcı araması isimden
  yapılır; `/ticket`, `/suggest` gibi akılda kalıcı kökleri gömmek
  keşfedilebilirliği düşürür. (3) Panel-köklü tasarımda sık işler
  (öneri gönder, bilete üye ekle) panel turuna girer.
- **Alt komutları daha da birleştirmek** (ör. `approve`/`deny`/`consider`
  → tek `incele durum:`): **kazanç sıfır**. Discord limiti üst kökleri
  sayar; alt komut birleştirmek slot açmaz, sadece inceleme döngüsünü
  yavaşlatır. Benzer şekilde `ticket add/remove`'un birleştirilmesi de
  kazançsız.
- **Prefix-only forum kısayollarını kaldırmak**: slot kazancı sıfır
  (zaten slash'ta yoklar); sadece geriye uyumluluk kırar.

### Limit bağlamı

Repoda toplam üst slash sayısı 100 global limiti aştığı için aşan komutlar
`main.py`'deki FINAL-3 düzeniyle guild kapsamına taşınıyor (100 global +
22 guild; bkz. `main.load_cogs` / `on_ready`). Bu alanın 3 slotu
boşaltması, yükleme sırasına göre guild taşmasına düşen başka 3 komutun
globale dönmesini ya da bir sonraki taşmayı geciktirmesini sağlar;
kesin hangi komutların etkileneceği cog yükleme sırasına bağlıdır.

## 4. Grup bazında tasarım kararı

İlke: **kök callback = panel (nadir ayar), yapraklar = doğrudan slash
parametresi (sık/orta eylem)**. Panel hiçbir sık işin önüne konmaz.

| Grup | Kök davranışı | Yaprak davranışı | Neden |
|---|---|---|---|
| `/ticket` | Parametresiz `/ticket` `TicketSetupView` panelini açar (kategori/log/rol select + hızlı kurulum + panel gönder butonu, `setup.py:271`) | `setup` parametresiz doğrudan gönderir; `add`/`remove` üye seçiciyle doğrudan | Kurulum nadir → panel doğru; `add`/`remove` bilet içinde canlı çalışır → panel/modal ek turu kabul edilemez. Paneldeki "Destek Paneli Gönder" butonu zaten `setup`'ın işini yapıyor; slash yaprağı, paneli açmaya gerek kalmadan tek tık yoludur. |
| `/form` | Parametresiz `/form` `FormSetupView` panelini açar (hızlı kurulum, özel form modalı, fabrika ayarı, web panel notu, `setup.py:1006`) | `olustur`: 11 parametre doğrudan slash'ta (choice + kanal seçiciler); `sil`: autocomplete'li doğrudan; `mesaj`: autocomplete'li doğrudan, kanal = mevcut kanal | Kurulum nadir → kök panel. `olustur`'un modal karşılığı panelde zaten var; slash yaprağı, koşullu zorunlulukları (`hedef_kanal`/`hedef_roller`/`yayin_kanali`) hazır hata embed'leriyle anında bildirdiği ve betiklenebilir olduğu için birincil yol olarak kalır — ama **kökün altında**, bağımsız üst slot olarak değil. `mesaj`'da hedef kanal bağlamı mevcut kanal olduğundan panel kanal seçimi eklemek gereksiz sürtünme. |
| `/forum` | Parametresiz `/forum` `ForumSetupView` panelini açar (hızlı kurulum + web notu, `setup.py:1322`) | `olustur`/`mesaj`/`sil` doğrudan parametreyle | Ayar panelde; kanal/post eylemleri tek parametre dizisiyle biter. `mesaj` serbest metin istediği için modal, slash parametresinden daha yavaş olurdu. |
| `/suggest` | Parametresiz: `manage_guild` sahiplerine `SuggestionSetupView` paneli, kalanlara kullanım embed'i; prefix'te metinli kullanım gönderime düşer | `gonder` tek serbest metin parametresiyle doğrudan; `channel` kanal seçiciyle; `approve`/`deny`/`consider` autocomplete'li `suggestion_id` + opsiyonel not | Gönderme herkese açık ve sık: modal/panel bu işi yavaşlatır, slash metni yeterli. İnceleme üçlüsünü birleştirmek slot kazandırmaz (bkz. §3). `channel` ayarı panelden de yapılabiliyor; slash yaprağı tek tık kısayol olarak aynı kökte durur. |

## 5. Sonuç tablosu

| Ölçü | Önce | Sonra | Fark |
|---|---:|---:|---:|
| Üst slash slotu (limit sayaçları) | 7 | 4 | **−3** |
| Slash'ta görünen düğüm (kök + alt komut) | 18 | 18 | 0 |
| Prefix girişi (alias hariç) | 21 | 21 | 0 |
| Kayıt sayısı (kod) | 21 | 21 | 0 |
| Alt komut sayısı | 11 | 14 | +3 (form'un 3 bağımsız komutu alt komuta dönüşür) |

Özet: bu alandaki tek gerçek flat fazlalık form'un üç bağımsız üst
slash'ıdır. `/form` altına indirmek 3 slot kazandırır, hiçbir prefix
yolunu kırmaz (forum desenindeki `with_app_command=False` kısayollarla),
sık işleri panel arkasına sokmaz. Diğer üç kök zaten doğru yapıda;
onlarda yapılacak birleştirme ya kazançsız (alt komut birleştirme) ya da
keşfedilebilirlik/yetki maliyeti getirir (tek kök).

## 6. Uygulama notları (önerinin arkasından gelecek iş için)

- `tests/test_slash_ticket_form.py` içindeki `EXPECTED_SLASH` kaydı
  (`form_olustur`, `form_sil`, `form_mesaji_gonder` üst kökleri) yeni
  ağaca göre güncellenmeli; `EXPECTED_PREFIX` aynen kalır.
- `forms.py` handler içi başarı embed'leri ve `/form`/`/form_olustur`
  docstring'lerindeki komut yazımları yeni adlara (`/form olustur` vb.)
  çevrilmeli.
- Taşınan handler'ların `kumiho_check("owner")` denetimleri ve
  autocomplete bağları (`_form_id_autocomplete`) alt komutlarda da
  çalışacak şekilde korunmalı.
- Bu belge araştırma/öneri kapsamındadır; ürün kodu değiştirilmedi,
  push/deploy yapılmadı.

## 7. Doğrulama kayıtları

- AST taraması: 4 dosyada dekoratör dökümü (1.2/1.3 tabloları bu dökümden).
- Runtime: 4 cog sahte bot'a yüklendi; üst kökler `ticket`, `form`,
  `form_olustur`, `form_sil`, `form_mesaji_gonder`, `forum`, `suggest`
  (7 slot); `bot.walk_commands()` prefix girişi sayısı 21 (help hariç).
- DB: `core/database.py` ve `main.py` tarandı; komut bazlı kullanım
  sayacı içeren tablo yok (`bot_commands_registry` statik listedir).
- Ürün kodu değişikliği: yok. Test koşulmadı (değişen kod yok).

**Nihai Plan onayı (GRUP-5G, t_5fb33f37, 2026-12-12):** Bu belge nihai plan olarak işaretlendi; alan slotu değişmedi (7 → 4, −3 slot).
