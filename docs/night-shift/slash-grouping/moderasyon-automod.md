# GRUP-1 — Moderasyon + AutoMod + Permissions slash gruplama önerisi

> Kart: `t_b6475166` (GRUP-1). Kapsam: `Commands/administration/moderation.py` (1781 satır),
> `Commands/automod.py` (437 satır), `Commands/administration/permissions.py` (239 satır).
> Tür: **araştırma + tasarım önerisi; ürün kodu değişmedi.** Sayılar koddan AST/grep ile
> sayıldı (2026-12-12, bu branch'in HEAD'i), tahmin değil.
>
> **Nihai plan düzeltmesi (GRUP-1G, kart `t_8e9708da`):** önceki sürümdeki `/ceza`
> grubu **kaldırıldı**. Yerine kullanıcı kararıyla `/ban` grubu (alt komutlar:
> `ban`, `unban`, `softban`) ve `/timeout` grubu (`timeout`, `untimeout`) geldi.
> Bölge sonucu **27 → 11** üst-düzey slot (önceki öneriye göre ek 1 slot kazanç).
> Ayrıntı §6'daki Nihai Plan özetinde; aşağıdaki tablolar nihai plana göre güncellidir.

## 1. Mevcut envanter (koddan sayım)

### 1.0 Sayım yöntemi (üç ayrı sayı birbirine karıştırılmamalı)

| Terim | Anlamı | Neden önemli |
|---|---|---|
| **Üst-düzey slash slotu** | Discord'a ayrı top-level app-command kaydı | 100 global komut limiti **bunu** sayar; alt komut/grup slot yemez |
| **Yaprak komut** | Gerçek iş yapan handler (grup callback'i hariç) | Kullanıcının çalıştırabileceği asıl eylem/ayar sayısı |
| **Yüzey** | prefix (`f.`) ve/veya slash (`/`) erişimi | Aynı handler iki yüzeyi de verebilir (hybrid) |

### 1.1 `moderation.py` — 22 yaprak, 22 üst slot, hepsi hybrid (prefix+slash)

Hepsi `commands.hybrid_command` (AST: `hybrid_command=22`, `hybrid_group=0`, alt komut yok).
Alias'lar yalnızca prefix yüzeyindedir; slash slotunu artırmaz.

| # | Komut | Satır | Alias | Panelde var mı? | Not |
|---|---|---|---|---|---|
| 1 | `kick` | 183 | — | ✅ buton | üye boşsa seçim paneli |
| 2 | `ban` | 242 | — | ✅ buton | üye boşsa seçim paneli |
| 3 | `unban` | 301 | — | ✅ buton (modal) | Discord ID parametresi |
| 4 | `softban` | 348 | — | ✅ buton | ban + mesaj sil + anında unban |
| 5 | `timeout` | 425 | — | ✅ Mute/Unmute butonu | üye boşsa seçim paneli |
| 6 | `untimeout` | 498 | — | ✅ (mute akışında) | timeout'un geri alma dalı |
| 7 | `purge` | 560 | — | ✅ buton (modal) | 1–500 mesaj |
| 8 | `slowmode` | 623 | `yavasmod`, `slow` | ✅ buton (modal) | `seconds` autocomplete var |
| 9 | `warn` | 706 | — | ❌ | DB'ye kayıtlı tek uyarı yolu |
| 10 | `warns` | 804 | `warnlist` | ❌ | üye boşsa seçim paneli |
| 11 | `clearwarn` | 835 | — | ❌ | tek uyarı kaydını siler |
| 12 | `vmute` | 884 | — | ❌ | ses |
| 13 | `vunmute` | 929 | — | ❌ | ses |
| 14 | `vdeafen` | 973 | — | ❌ | ses |
| 15 | `vundeafen` | 1018 | — | ❌ | ses |
| 16 | `vdisconnect` | 1062 | — | ❌ | ses |
| 17 | `vmove` | 1114 | — | ❌ | ses |
| 18 | `create_channel` | 1184 | — | ❌ | kanal oluşturur |
| 19 | `delete_channel` | 1209 | — | ❌ | kanal siler (yıkıcı) |
| 20 | `nuke` | 1251 | — | ✅ buton + onay | kanal klonlayıp sıfırlar |
| 21 | `modlogs` | 1309 | `history`, `modlog` | ❌ | işlem geçmişi listesi |
| 22 | `modpanel` | 1365 | `mod_panel` | panelin kendisi | butonlu panel girişi |

Panel kapsamı kanıtı: `ModPanelView` butonları `moderation.py:1720-1777`
(Kick, Ban, Softban, Mute/Unmute, Unban, Purge, Nuke, Lock/Unlock, Slowmode);
onaylı çalıştırma `_execute` `:1450-1469`. Panel **9 eylemi** kapsar; ses komutları,
`warn/warns/clearwarn`, kanal oluştur/sil ve `modlogs` panel **dışındadır** —
bu kartın gruplama hedefi tam da bu panel-dışı kalemlerdir.

### 1.2 `automod.py` — 6 yaprak, 1 üst slot (zaten gruplu), hepsi hybrid

AST: `hybrid_group=1`, yaprak `command=6` (4 toggle + `whitelist add/remove`).
Listerener'lar (`on_message`:116, `on_message_edit`:99) ve `cleanup_spam_history`
loop'u komut değildir, sayıma girmez.

| Komut | Satır | Tür | Not |
|---|---|---|---|
| `/automod` (grup callback) | 245 | hybrid_group, `invoke_without_command` | boş çağrıda embed + `AutoModSetupView` paneli (log kanalı / whitelist rolü select'leri, `setup.py:1226`) |
| `automod antilink` | 295 | yaprak | `action` Aç/Kapat choice |
| `automod antispam` | 308 | yaprak | `action` Aç/Kapat choice |
| `automod antiprofanity` | 321 | yaprak | `action` Aç/Kapat choice |
| `automod antizalgo` | 334 | yaprak | `action` Aç/Kapat choice |
| `automod whitelist` (alt grup callback) | 345 | hybrid alt grup | boş çağrıda bilgi embed'i |
| `automod whitelist add` | 365 | yaprak | `domain` parametresi |
| `automod whitelist remove` | 402 | yaprak | `domain` parametresi |

Yani kart metnindeki "automod aç/kapa en az 5": **4 toggle yaprağı + whitelist add/remove = 6 yaprak**,
ama tamamı zaten **1 üst slotu** paylaşıyor. Buradan kazanılacak slot yok; doğru model zaten burada.

### 1.3 `permissions.py` — 8 yaprak, 4 üst slot, **slash-only** (prefix yok)

AST: `app_commands.command=2` + `app_commands.Group=2` (yetki :22, panel-yetki :170), yaprak 8.
Docstring'lerdeki `` `{prefix}yetki_ekle` `` satırları yanlıştır/eski göç kalıntısıdır —
decorator'lar `app_commands.*` olduğu için bu komutların prefix yüzeyi **yoktur**.

| Üst slot | Yapraklar (satır) | Not |
|---|---|---|
| `/yetki` (grup) | `ekle` :31, `kaldir` :71, `listele` :98 | `command_permissions` tablosuna rol yetkisi |
| `/komut-kapat` | tek başına :128 | komutu sunucu genelinde kapatır |
| `/komut-ac` | tek başına :151 | kapatılan komutu geri açar |
| `/panel-yetki` (grup) | `ekle` :183, `sil` :205, `listele` :220 | `panel_access_controls` (web paneli rolü) |

### 1.4 Alan toplamı (bu kartın başlık sayıları)

| Ölçü | moderation | automod | permissions | **Toplam** |
|---|---|---|---|---|
| Üst-düzey slash slotu | 22 | 1 | 4 | **27** |
| Yaprak komut | 22 | 6 | 8 | **36** |
| Grup callback'i (panel/embed açan) | 0 | 2 | 0 | **2** |
| Prefix ile çağrılabilen düğüm | 22 | 8 | 0 | **30** |

## 2. Sınıflandırma ve kanıt proxy'leri

**DB'de kullanım istatistiği yok.** Kanıt: `bot_commands_registry` şeması yalnızca
`command_name/category/description/default_access` tutar (`main.py:670-691`), sayaç kolonu yok;
`main.py:810/826`'da error handler'lar dışında komut-kullanım loglama handler'ı yok,
Events/ altında da komut kullanımını sayan kod bulunmadı. `warns` tablosu ve mod-log geçmişi
*işlem* kaydıdır, komutun kaç kez çalıştırıldığının ölçüsü değildir. Dolayısıyla
sıklık proxy'leri kod yapısından alındı:

| Proxy | Değerlendirme |
|---|---|
| **Cooldown** | Üç dosyada da **0** `cooldown` decorator'ı (AST doğruladı) → ayırt edici değil, kullanılamadı |
| **Panel erişimi** | 9 moderasyon eylemi `/modpanel` butonlarından da erişilebilir (bkz. §1.1) |
| **Eylem vs ayar** | moderation = anlık eylem; automod = kalıcı JSON ayarı; permissions = kalıcı DB ayarı |
| **Parametre hızı** | kick/ban/timeout/warns'ta üye boşsa seçim paneli, slowmode'da autocomplete var → doğrudan slash hızlı |
| **Tekrar/günlük** | purge/timeout/kick/ban olay anında tekrarlanır; kanal oluştur-sil, yetki ayarı ayda bir |

| Sınıf | Komutlar | Gerekçe |
|---|---|---|
| **SIK** — doğrudan slash kalır | `kick`, `purge`, `warn`, `modpanel` | Olay-anı hızı; panel buton yolu da dursun ama uzman yolu kısalmasın. `warn` panelde yok ve tek kayıtlı uyarı yolu. `modpanel` paneli sevenlerin girişi |
| **SIK grup** — tek üst slot, alt komut + parametre | `ban` grubu (`ban`, `unban`, `softban`), `timeout` grubu (`timeout`, `untimeout`) | Kullanım sıklığı yüksek kalemler grupta toplandı (kullanıcı kararı, GRUP-1G): üst komut + alt seçim hâlâ 2 dokunuş ve üye/autocomplete parametreleri korunur; geri-alma yaprakları (`unban`/`untimeout`) aynı slotta doğal tamamlayıcıdır. Doğrudan top-level `ban`/`timeout` slotları kalkar |
| **ORTA** — üst grup altında alt komut | `slowmode`, `warns`, `modlogs`, ses 6'lısı, `create_channel`, `delete_channel`, `nuke` | Tek başına az kullanılıyor ama iş anında lazım; grup + parametre hâlâ 2 dokunuş |
| **NADIR** — tek giriş altında | automod 6 yaprağı (zaten böyle), permissions 8 yaprağı, `clearwarn` | Kalıcı ayar / tekil kayıt silme; seyrek, keşfedilebilirlik ön planda |

## 3. Gruplama tasarımı ve slot kazancı

| Yeni üst komut | İçindeki yapraklar (yeni ad → eski ad) | Eski slot | Yeni slot | Kazanç |
|---|---|---|---|---|
| *(doğrudan)* `/kick` | kick | 1 | 1 | 0 |
| *(doğrudan)* `/purge` | purge | 1 | 1 | 0 |
| *(doğrudan)* `/warn` | warn | 1 | 1 | 0 |
| *(doğrudan)* `/modpanel` | modpanel | 1 | 1 | 0 |
| `/ban` | `ban`, `unban`, `softban` | 3 | 1 | **2** |
| `/timeout` | `timeout`, `untimeout` | 2 | 1 | **1** |
| `/ses` | `mute`, `unmute`, `deafen`, `undeafen`, `disconnect`, `move` → vmute…vmove | 6 | 1 | **5** |
| `/kanal` | `olustur`→create_channel, `sil`→delete_channel, `nuke`, `slowmode` | 4 | 1 | **3** |
| `/kayit` | `liste`→modlogs, `uyarilar`→warns, `uyari-sil`→clearwarn | 3 | 1 | **2** |
| `/automod` | mevcut yapı aynen (6 yaprak + whitelist alt grubu) | 1 | 1 | 0 |
| `/yetki` | `rol-ekle`, `rol-kaldir`, `liste`, `komut-kapat`, `komut-ac`, `panel-ekle`, `panel-sil`, `panel-liste` | 4 | 1 | **3** |
| **Toplam** | 36 yaprağın tamamı korunur | **27** | **11** | **16 slot (−%59)** |

İsim çakışması kontrolü: `/ses`, `/kanal`, `/kayit`, `/ban`, `/timeout` adlarıyla çakışan
mevcut top-level komut kodda bulunmadı (yalnızca aday adlarıyla grep); uygulama anında
registry üzerinden tekrar doğrulanmalı. Notlar: `/ban ban` ve `/timeout timeout`
yollarında üst komut adı alt komutta tekrar eder — nihai plan bu adlandırmayı aynen
korur (kullanıcı kararı); kazanç üst slot sayısından gelir, alt komut slot yemez.
`softban` "ban + sil + geri al" bileşiği olduğu için yaşam döngüsünün ban tarafında
(`/ban` altında) kalır; geri-alma yaprakları da kendi eylem ailesiyle (`unban` → `/ban`,
`untimeout` → `/timeout`) eşleşir.

### Global limit bağlamı

- Toplam üst-düzey slash **122** (`tests/test_slash_global_limit.py` global+taşma=122'yi pinler);
  Discord global limiti **100**, aşan **22** komut `main.py:505-533` `_slash_overflow` ile
  guild kapsamına taşınıyor. Administration cog'ları **önce** yükleniyor (`main.py:541`),
  yani bu alanın slotları global kotayı ilk kullananlardan; buradan boşalan her slot,
  taşmadaki bir komutu globale geri taşır.
- Bu alan tek başına **16 slot** kazandırır: 122 → 106, guild taşma 22 → **6**.
  Global 100 limiti tek başına kapanmaz (hâlâ 6 aşım var); diğer grupların kazançlarıyla
  birleşirse sıfırlanır. Guild sınırı (sunucu başına 22'ye kadar özel komut kaydı,
  taşma sayısı 6) bu sayıyla rahat eder. Tüm GRUP belgelerinin birleşik nihai
  toplamı üst kart yorumunda **122 → 53** olarak verilmiştir; bu alanın tek başına
  katkısı yukarıdaki 16 slottur (önceki `/ceza`'lı öneriye göre ek **1 slot**: eski
  `ban`+`timeout`+`/ceza` = 3 slot → yeni `/ban`+`/timeout` = 2 slot).

## 4. Her grup için tasarım kararı (parametre mi, panel mi?)

| Grup | Karar | Neden |
|---|---|---|
| Doğrudan SIK 4'lü (`kick/purge/warn/modpanel`) | **Doğrudan parametre** (mevcut üye seçici/autocomplete korunur), panel yok | Olay anında hız belirleyici. `/modpanel` zaten buton sevenlere açık; herkes için tek panel kapısı yapmak (panel → buton → modal/seçim → onay) **her işi 3-4 etkileşime** çıkarır, sık eylemi yavaşlatır. SIK sınıfının tanımı da bunu söyler |
| `/ban` | **Alt komut + doğrudan parametre** (`ban`/`unban`/`softban`); yıkıcı `softban` istenirse mevcut `ModConfirmView` deseni yaprak içinde seçilir, panel/modal yok | Ban yaşam döngüsü tek slotta: verme (SIK), geri alma (ID parametreli) ve softban bileşiği aynı ailede. Üye seçici/autocomplete alt komutta aynen sürer; panel yolu (`/modpanel` butonları) ayrıca kalır, bu grup paneli tekrarlamaz |
| `/timeout` | **Alt komut + doğrudan parametre** (`timeout`/`untimeout`); mevcut üye seçim paneli/adaptive süre parametreleri yaprakta korunur | Susturma ve geri alma aynı eylem ailesi; ikisi de olay anında, panel adımı olmadan çalışmalı. `/modpanel` Mute/Unmute butonları yan yol olarak kalır |
| `/ses` | **Alt komut + doğrudan parametre**; boş `/ses` çağrısı kullanım embed'i (automod deseni) | Ses eylemleri tek hedef + kanal bağlamlı; üye/channel parametresi yeterli. Panelde zaten yoklar, panel eklemek yeni yüzey demek. `invoke_without_command` embed'i keşfedilebilirliği verir |
| `/kanal` | **Alt komut + parametre**; `nuke`/`sil` yaprakları kendi içinde mevcut onay embed'ini korur | Yıkıcılık yaprak seviyesinde onaylanmalı, giriş paneli değil. `slowmode` autocomplete'i alt komutta aynen sürer. Panelin Lock/Unlock'u panelde kalmaya devam eder (bu grup paneli tekrarlamaz) |
| `/kayit` | **Alt komut + parametre**, sonuç embed'i aynen | Tamamı salt-okunur liste/silme; panelin katacağı adım yok. `clearwarn` NADIR olduğu için burada kaybolur ama uyarı bağlamında bulunur |
| `/automod` | **Mevcut hibrit desen korunur**: boş çağrı panel, alt komutlar parametre | Zaten doğru örnek: tek toggle = 1 choice parametresi (panelden ucuz); panelin asıl değeri slash parametresiyle yapılamayan işler — log kanalı select'i, ignored-role select'i (`setup.py:1226-1235`). Toggle'ları panele taşımak kazanç değil, adım ekler |
| `/yetki` | **Alt komut + doğrudan parametre**, panel yok; liste yaprakları embed döner | Rol/üye hedefleri Discord'un native parametre tipleri; panel modalı aynı bilgiyi ister + adım ekler. İyileştirme notu: `komut_adi` şu an serbest metin — uygulama aşamasında komut ağacından autocomplete eklenmeli (bu, panelden daha ucuz ve daha güvenli) |

Uygulama notları (tasarım kararı gerektirenler, bu kartın kapsamında değil):

1. **Prefix adları değişir** (`f.vmute` → `f.ses mute`). Moderatör kas hafızası için eski
   prefix adları bir geçiş dönemi alias olarak korunmalı; slash tarafında alias yoktur,
   top-level ad değişimi kaçınılmazdır.
2. **DB anahtarları:** `command_permissions.command_name` eski adlarla yazıyor
   (`permissions.py:41,56`). Grup adlarına geçişte eski satırların yeni kanonik adlara
   eşlenmesi/migration gerekir; yoksa mevcut özel yetkiler sessizce yetim kalır.
3. `/yetki` slash-only kalmalı (prefix yüzeyi açmak slot kazandırmaz). `app_commands.Group`
   boş çağrıyı desteklemez; sekiz yaprak tek grupta Discord'un 25 alt-komut sınırının içindedir.

## 5. Sonuç tablosu

| Alan | Önceki üst slot | Sonraki üst slot | Yaprak (değişmez) |
|---|---|---|---|
| moderation | 22 | 9 (4 doğrudan + `/ban` + `/timeout` + `/ses` + `/kanal` + `/kayit`) | 22 |
| automod | 1 | 1 (mevcut grup aynen) | 6 |
| permissions | 4 | 1 (`/yetki`) | 8 |
| **Bölge toplamı** | **27** | **11** | **36** |
| Bot geneli (FINAL-3 ölçümüyle) | 122 (100 global + 22 guild taşma) | 106 (100 global + 6 guild taşma) | — |

**Özet:** 36 yaprağın hiçbiri silinmiyor; SIK dört komut doğrudan slash olarak kalıyor,
`ban`/`timeout` aileleri kendi üst gruplarında parametre doldurmayla sürüyor,
panel-dışı NADIR/ORTA kalemler `/ses`, `/kanal`, `/kayit` altında ve permissions tek
`/yetki` altında toplanıyor; bölge **16 üst-düzey slot** kazanıyor (**27 → 11**).
AutoMod zaten bu desenin çalışan örneği olduğu için değişmiyor — öneri, onun desenini
permissions'a ve panel-dışı moderasyon kuyruğuna uygulamaktır.

## 6. Nihai Plan özeti (GRUP-1G — kullanıcı düzeltmesi sonrası)

Önceki sürümün `/ceza` grubu **kaldırıldı**. Nihai yapı:

- **Doğrudan kalanlar (4 slot):** `/kick`, `/purge`, `/warn`, `/modpanel`
  (mevcut üye seçici/autocomplete ve panel buton yolları aynen korunur).
- **`/ban` grubu (1 slot):** alt komutlar `ban`, `unban`, `softban` — alt komut +
  doğrudan parametre; panel/modal kapısı yok (`softban` yaprağında mevcut onay deseni sürer).
- **`/timeout` grubu (1 slot):** alt komutlar `timeout`, `untimeout` — alt komut +
  doğrudan parametre; panel kapısı yok.
- **Diğer gruplar:** `/ses` (6 ses yaprağı), `/kanal` (`olustur`/`sil`/`nuke`/`slowmode`),
  `/kayit` (`liste`/`uyarilar`/`uyari-sil`), `/automod` (mevcut haliyle), `/yetki`
  (permissions'ın 8 yaprağı tek üst altında).
- **Slot hesabı:** eski öneri `ban` (1) + `timeout` (1) + `/ceza` (1) = 3 slot →
  yeni `/ban` (1) + `/timeout` (1) = 2 slot; **ek 1 slot kazanç**. Bölge toplamı
  **27 → 11** (moderation 22 → 9, automod 1 → 1, permissions 4 → 1), 36 yaprağın
  tamamı korunur. Bu alanın tek başına bot geneline etkisi 122 → 106 (guild taşma
  22 → 6); tüm grupların birleşik nihai toplamı üst kart yorumunda 122 → 53 olarak
  verilmiştir.
- **Uygulama notları geçerli:** prefix ad geçişinde eski adlar bir süre alias kalmalı;
  `command_permissions.command_name` satırları yeni kanonik adlara eşlenmeli
  (bkz. §4 uygulama notları). Bu kart yalnızca belgeyi günceller; ürün kodu değişmez.
