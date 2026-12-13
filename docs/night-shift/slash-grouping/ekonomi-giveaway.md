# GRUP-2: Ekonomi + Giveaway slash gruplama önerisi

Kapsam: `Commands/economy.py` (2702 satır) + `Commands/giveaways.py` (528 satır).
Bu belge **araştırma/öneri**dir; ürün kodu değiştirilmedi. Sayılar AST ile
dekoratörlerden sayıldı (tahmin değil), satır referansları bu branch'teki
dosyalara aittir.

**Bağlam (neden slot lazım):** Discord global slash limiti 100; canlıda dolu
ve 22 komut guild kapsamına taşmış durumda (`main.py:505-535` FINAL-3
overflow mantığı; canlı log özeti `docs/night-shift/WALKTHROUGH.md` FINAL-3
kaydı: "Global slash sync tamamlandı: 100 komut", "Guild slash sync …
22 komut"). Alt komutlar üst-düzey slot **tüketmez** (limit üst-düzey
komut sayısına uygulanır; grup limitleri ayrıdır — bir grupta en fazla
25 alt komut olabilir). Bu alan tek başına **31 üst-düzey slot** yiyor;
kazanım hesabı §5'tedir.

> `econpanel` notu: Görev metnindeki "econpanel dahil" için repo genelinde
> arama yapıldı — `Commands/*.py` içinde `econpanel`/`economy_panel`
> adında bir komut veya View **yok**. Ekonomide panel deseni yok; mevcut
> desenler: üst grup kökünde ephemeral bilgi embed'i (`/perk`, `/farm`,
> bkz. §4). Tek mega-panel (modpanel tarzı) önerilmiyor — sık işler paneli
> beklememeli (görev uyarısı + §2 gerekçesi).

## 1. Mevcut envanter (koddan sayıldı)

Sayım kuralı: alias'lar slash slotu tüketmez (hybrid `aliases` yalnız
prefix yolunu etkiler), bu yüzden **slot sayımı alias'sızdır**. "Yaprak"
= bağımsız çağrılabilir komut (üst-düzey hybrid_command veya grup alt
komutu). Grup kökleri (`invoke_without_command=True`) ayrıca çağrılabilir
prefix yollarıdır; envanter tablosunda ayrıca gösterildi.

### 1a. `Commands/economy.py` — 28 üst `hybrid_command` + 2 grup (6 alt komut)

| # | Komut | Satır | Tip | Not |
|---|-------|-------|-----|-----|
| 1 | `balance` (alias `bal`,`wallet`) | :582 | üst | üye paramı opsiyonel |
| 2 | `deposit` (alias `dep`) | :622 | üst | miktar autocomplete `_ac_amount` |
| 3 | `withdraw` (alias `with`) | :690 | üst | miktar autocomplete |
| 4 | `daily` | :754 | üst | sıfır param, 24 sa cooldown (:776 `now+86400`) |
| 5 | `work` | :791 | üst | sıfır param, 30 dk cooldown (:833 `now+1800`) |
| 6 | `beg` | :849 | üst | sıfır param, `@commands.cooldown(1,30)` |
| 7 | `fish` | :875 | üst | sıfır param, DB cooldown 120 sn (:916) |
| 8 | `hunt` | :930 | üst | sıfır param, DB cooldown 180 sn (:971) |
| 9 | `mine` | :985 | üst | sıfır param, DB cooldown 180 sn (:1027) |
| 10 | `shop` (alias `store`) | :1047 | üst | eşya listeler |
| 11 | `buy` | :1073 | üst | eşya autocomplete `_ac_shop_item` |
| 12 | `sell` | :1141 | üst | eşya autocomplete `_ac_sell_item` |
| 13 | `inventory` (alias `inv`) | :1218 | üst | üye paramı opsiyonel |
| 14 | `use` | :1247 | üst | eşya autocomplete `_ac_usable_item` |
| 15 | `slots` | :1320 | üst | bahis autocomplete, cd 5 sn |
| 16 | `gamble` (alias `cfg`) | :1427 | üst | secim choices + bahis ac, cd 5 sn |
| 17 | `roulette` | :1509 | üst | tahmin+bahis ac, cd 5 sn |
| 18 | `blackjack` (alias `bj`) | :1589 | üst | bahis ac, cd 5 sn |
| 19 | `highlow` (alias `hl`) | :1779 | üst | bahis ac, cd 5 sn |
| 20 | `crime` | :1868 | üst | sıfır param, cd 2700 sn (45 dk) |
| 21 | `scratch` | :1915 | üst | sıfır param, cd 5 sn; `scratch_card` eşyası gerekir |
| 22 | `rob` (alias `steal`) | :1950 | üst | üye paramı zorunlu, deco cd 10 sn + DB 600 sn (:2010) |
| 23 | `pay` (alias `give`) | :2083 | üst | üye+miktar param, cd 5 sn |
| 24 | `marry` | :2147 | üst | üye paramı; `ring` eşyası gerekir |
| 25 | `divorce` | :2255 | üst | sıfır param, tek-seferlik durum değişimi |
| 26 | `profile` (alias `prof`) | :2292 | üst | üye paramı opsiyonel |
| 27 | `leaderboard` (alias `lb`,`richest`) | :2341 | üst | sıfır param, cd 5 sn |
| 28 | `cooldowns` (alias `cd`) | :2383 | üst | sıfır param, cd 5 sn |
| G1 | `perk` grubu (kök :433) | — | grup | kök = bilgi embed'i (ephemeral) |
| G1.1 | `perk color` | :453 | alt | `chat_color` perk'i gerekir (50.000c) |
| G1.2 | `perk title` | :531 | alt | `custom_title` perk'i gerekir (100.000c) |
| G2 | `farm` grubu (kök :2423) | — | grup | kök = bilgi embed'i (ephemeral) |
| G2.1 | `farm plant` | :2446 | alt | ürün autocomplete `_ac_crop` |
| G2.2 | `farm water` | :2511 | alt | sıfır param |
| G2.3 | `farm status` | :2555 | alt | sıfır param |
| G2.4 | `farm harvest` | :2599 | alt | sıfır param |

Ara toplam ekonomi: **30 üst-düzey slash slotu** (28 komut + 2 grup),
**34 yaprak komut** (28 + 6 alt), +2 grup kökü çağrılabilir yol.

Ayrıca: `on_message` listener (:393, master_crown kontrolü — komut
değil, slot tüketmez); `EPHEMERAL_COMMANDS` kümesi (:99-104) kişisel
yanıtları gizli tutar ve grup yollarını string olarak listeler
(`"perk color"`, `"farm plant"` …) — gruplama değişirse burası da
güncellenmeli (uygulama notu, §6).

### 1b. `Commands/giveaways.py` — 1 grup (4 alt komut)

| # | Komut | Satır | Tip | Not |
|---|-------|-------|-----|-----|
| G3 | `giveaway` grubu (alias `gway`,`cekilis`, kök :154) | — | grup | kök = `GiveawaySetupView` panel embed'i (`Commands/administration/setup.py`, ephemeral) |
| G3.1 | `giveaway start` | :189 | alt | süre+ödül param; `@kumiho_check('owner')` |
| G3.2 | `giveaway end` | :289 | alt | message_id autocomplete `_active_giveaway_autocomplete` (:523) |
| G3.3 | `giveaway reroll` | :338 | alt | message_id autocomplete `_history_giveaway_autocomplete` (:524) |
| G3.4 | `giveaway list` | :440 | alt | **check yok** — grup kökü owner-check'li ama bu alt komutta decorator'da `kumiho_check` görünmüyor (davranış notu, §6) |

Katılım komutu **yok**: çekilişe giriş 🎉 reaksiyonuyla (`:247` ekleme,
`:104/:119` kazanan hesabı) — bu yüzden "katıl" diye bir slash slotu
zaten harcanmıyor. Herkese açık tek eylem reaksiyon; komutlar yalnız
yöneticinin (start/end/reroll owner, list kontrolsüz).

Ara toplam giveaway: **1 üst-düzey slot**, **4 yaprak**, +1 grup kökü.

### 1c. Alan toplamı

| Ölçü | Ekonomi | Giveaway | Toplam |
|------|---------|----------|--------|
| Üst-düzey slash slotu | 30 | 1 | **31** |
| Yaprak komut | 34 | 4 | **38** |
| Grup kökü (ek çağrılabilir yol) | 2 (perk, farm) | 1 (giveaway) | 3 |
| Toplam çağrılabilir yol | 36 | 5 | 41 |

## 2. Kullanım sıklığı / priorite sınıflandırması

**Kanıt sınırı (önemli):** DB'de komut kullanım istatistiği **yok**.
`bot_commands_registry` tablosu yalnız `command_name, category,
description, default_access` tutar ve her `on_ready`'de silinip
`walk_commands()` çıktısıyla yeniden yazılır (`main.py:667-691`) —
kullanım sayısı kolonu yok. Web panelindeki komut yönetimi de bu
registry'den beslenir. Yani "panelden erişim var mı / kaç kez
kullanıldı" proxy'leri bu alanda **kullanılamaz**; aşağıdaki
sınıflandırma kanıtlı yapısal proxy'lere dayanır ve hiçbiri kullanım
sayısı uydurmaz:

- **Cooldown uzunluğu/ritmi** — tekrar döngüsünün kanıtı: `daily`
  86400 sn (günlük ritüel), `work` 1800 sn, `crime` 2700 sn,
  `fish` 120 sn / `hunt`+`mine` 180 sn (kısa döngülü grind),
  `rob` DB 600 sn. 5 sn'lik decorator cooldown'lar (slots, gamble,
  roulette, blackjack, highlow, scratch, pay, leaderboard,
  cooldowns) ritüel değil anti-spam'dir — sıklık kanıtı sayılmaz.
- **Parametre maliyeti** — sıfır-param komutlar (daily, work, beg,
  fish, hunt, mine, crime, scratch, divorce, leaderboard,
  farm water/status/harvest) alt komut seçimi dışında maliyet
  taşımaz; param+autocomplete'li komutlar (buy/sell/use/plant,
  bahisler, pay, rob) zaten seçim yazmayı göze aldıran işlerdir.
- **Eylem mi ayar mı** — perk color/title, marry/divorce durumu
  tek seferlik değiştiren durum/ayar işleridir; grind ve bahis
  tekrarlanan eylemdir. Ayar işleri NADIR'a, tekrar döngüsü kanıtlı
  eylemler SIK/ORTA'ya adaydır.
- **Eşya kapısı** — `scratch` (`scratch_card`), `use` (padlock/
  scratch_card), `perk *`, `marry` (`ring`) önkoşul eşya ister;
  ana akışta "önce shop'a git" ara adımı doğar. Bu, tek başına
  panel sebebi değildir (autocomplete eşya adını çözer) ama grubun
  semantiğini belirler (bkz. §4 gamble/scratch notu).
- **Erişim** — ekonomi komutlarının tamamı `kumiho_check('public')`;
  giveaway'de kök/start/end/reroll `owner`, list kontrolsüz.
  Yetki farkı gruplama kararını etkilemez, yalnız §6 notu olarak
  kaydedildi.

### Sınıflar

**SIK — doğrudan slash kalmalı** (sıfır/düşük parametre, ritüel ya da
ana eylem döngüsü):
- `daily` (24 sa ritüel, sıfır param), `work` (30 dk döngü, sıfır
  param; shop eşya açıklamaları da `/work`'u vitrin komutu olarak
  yazar — `Commands/economy.py:38-60`), `pay` (üye+miktar; sosyal
  transfer, member-picker + amount autocomplete hazır; 5 sn cd
  yalnız anti-spam, iş gün içi tekrarlıdır).

**ORTA — alt komut altında kalmalı** (tekrarlı ama param'lı ya da
döngüsel-grind; alt komut seçimi marjinal maliyet):
- `/wallet` kökü balance görüntüsünü verirken (SIK'ın hızlı yolu
  kök sayesinde korunur): `deposit`, `withdraw`, `profile`,
  `leaderboard`, `cooldowns` (bakiye hareketi + salt-okunur
  sorgular).
- `/earn`: `beg`, `crime`, `fish`, `hunt`, `mine` (sıfır param
  grind kümesi; cd kanıtı 30 sn–45 dk).
- `/gamble`: `slots`, `gamble`, `roulette`, `blackjack`, `highlow`,
  `scratch` (hepsi hazır `_ac_bet` autocomplete'li; scratch sıfır
  param ama `scratch_card` kapılı — küme içinde tutuldu).
- `/market` kökü shop listesini verirken: `buy`, `sell`.
- `/inventory` kökü envanter görüntüsünü verirken: `use`.
- `/social`: `rob` (üye paramlı + 600 sn DB cd → hızlı tekrar kanıtı
  yok; ORTA doğru sınıf).
- `/farm` altları (mevcut hâliyle): `plant`, `water`, `status`,
  `harvest` — zaten gruplu, değişiklik kök davranışında (§4).

**NADIR — tek giriş altında panel/embed ile** (tek seferlik
durum/ayar):
- `/perk` kökü + `color`, `title` (mevcut; 50k/100k kapılı, ayar
  nitelikli — aynen kalmalı).
- `/social` içinde `marry`, `divorce` (durum değişimi; marry `ring`
  kapılı).
- `/giveaway` kökü panel embed'i (mevcut; kurulum sihirbazı
  `GiveawaySetupView` — NADIR deseninin working örneği).

## 3-4. Gruplama tasarımı ve grup bazında tasarım kararı

İlke (görev uyarısıyla aynı): **sık işler doğrudan parametre
doldurtur; panel yalnız nadir ayar/kurulum için.** Hiçbir gruba
modpanel tarzı tek-buton paneli konmuyor. Her grubun kök davranışı
aşağıda gerekçesiyle tek tek kararlaştırıldı.

| Üst komut | Alt komutlar | Tip / kök davranışı | Karar gerekçesi |
|-----------|--------------|---------------------|-----------------|
| `/daily` | — | doğrudan yaprak (sıfır param) | 24 sa ritüel; alt komut seçimi bile sürtünme. SIK. |
| `/work` | — | doğrudan yaprak (sıfır param) | 30 dk ana kazanç döngüsü; shop metinleri bu adı vitrine yazıyor. SIK. |
| `/pay` | — | doğrudan yaprak (üye + miktar autocomplete) | Sosyal transfer ana eylemi; picker hazır, parametre doldurma hızlı. ORTA gruba atmak tasarruf eder ama bu alanın en "eylem" komutunu yavaşlatır — SIK sınıfı korundu. |
| `/wallet` | `deposit`, `withdraw`, `profile`, `leaderboard`, `cooldowns` | grup; **kök = balance embed'i** (eski `/balance` çıktısı) | Balance SIK hızlı yolu kökle korunur (`/wallet` ≈ eski `/balance`); hareket/sorgu alt komutları param gerektirir, panel gerekmez. |
| `/earn` | `beg`, `crime`, `fish`, `hunt`, `mine` | grup; kök = kısa bilgi/komut listesi embed'i | Beş sıfır-param grind tek semantik küme; kök yalnız yol gösterici (panel değil). Alt komut seçimi dışında maliyet yok. Not: `crime` 45 dk cd'li ama küme tutarlı. |
| `/gamble` | `slots`, `gamble`, `roulette`, `blackjack`, `highlow`, `scratch` | grup; kök = bilgi embed'i (oyun listesi + min bahis hatırı) | Hepsi `_ac_bet` autocomplete'li, aynı parametre şeması. `scratch`'in `/use scratch_card` ile çift yolu var; gamble içinde kalması "hemen oyna" akışını bozmuyor, ikisi de korunur. |
| `/market` | `buy`, `sell` | grup; **kök = shop listesi** (eski `/shop`) | `/shop` zaten salt listeleme; kök onun doğal karşılığı, buy/sell param+autocomplete'li alt komutlar. Panel açılmıyor. |
| `/inventory` | `use` | grup; **kök = inventory embed'i** (eski `/inventory`) | Envanter bakma sık, kullanma param'lı. Kök eski davranışı korur; `use` autocomplete'li alt komut. |
| `/social` | `rob`, `marry`, `divorce` | grup; kök = bilgi embed'i | `rob` ORTA (paramlı, 600 sn cd); `marry`/`divorce` NADIR durum işleri aynı giriş altında. Kök panel değil, yol gösterici embed. |
| `/farm` (mevcut) | `plant`, `water`, `status`, `harvest` | grup; **kök değişikliği önerisi: bilgi embed'i yerine status çıktısı** | Mevcut kök yalnız yardım embed'i veriyor; tarla döngüsünde sık iş "durumum ne"dir. Status köke alınırsa `/farm` ≈ eski `/farm status`, kalan üçü alt komut. (Küçük UX kararı; uygulanmazsa mevcut kök de kabul edilebilir — slot hesabı değişmez.) |
| `/perk` (mevcut) | `color`, `title` | grup; kök = bilgi embed'i (mevcut) | NADIR ayar; 50k/100k kapılı. Aynen kalmalı — örnek alınan NADIR deseni. |
| `/giveaway` (mevcut) | `start`, `end`, `reroll`, `list` | grup; kök = kurulum paneli embed'i + `GiveawaySetupView` (mevcut) | Zaten ideal bölünme: nadir kurulum panelden, sık/eylem işleri (start/end/reroll) param+autocomplete'li alt komuttan, list kök embed'inde de anılıyor. **Değişiklik yok.** |

Dikkat: `/wallet`, `/market`, `/inventory` köklerinin balance/shop/
inventory çıktısını vermesi "kök = en sık yaprak" desenidir; üçü de
ephemeral (mevcut `EPHEMERAL_COMMANDS` davranışı korunur — string
anahtarlar yeni yollara güncellenmeli, §6). Discord'un grup başına
25 alt komut limiti: en kalabalık grup `/gamble` (6) — limitin çok
altında.

### Prefix (f.) etkisi

Hybrid komutlar prefix'te de aynı yolu izler; bu öneri prefix
kullanıcıları için de yol değiştirir (`f.balance` → `f.wallet`,
`f.shop` → `f.market` vb.). Alias'lar (`bal`, `dep`, `inv`, `lb`…)
eski kısa yolların bir kısmını yaşatır ama üst yol değişimi
kullanıcıya duyurulmalı; uygulama PR'ında alias'ların yeni
subcommand'lara taşınması gerekir (tasarım kararı uygulama işine
ait; bu belge kod değiştirmez).

## 5. Sonuç tablosu (slot hesabı)

| Alan | Önceki üst-düzey slot | Sonraki üst-düzey slot | Kazanım |
|------|----------------------|------------------------|---------|
| Ekonomi | 30 (28 komut + perk + farm) | 11 (daily, work, pay, wallet, earn, gamble, market, inventory, social, farm, perk) | **−19** |
| Giveaway | 1 (giveaway) | 1 (giveaway) | 0 (zaten gruplu) |
| **Toplam** | **31** | **12** | **−19 slot** |

Yaprak sayısı korunur: 38 yaprak → 38 yaprak (doğrudan 3: daily,
work, pay; wallet kök(balance + 5 alt = 6; earn 5; gamble 6;
market kök/shop + 2 alt = 3; inventory kök + use = 2; social 3;
farm 4; perk 2; giveaway 4; toplam 3+6+5+6+3+2+3+4+2+4 = 38).
Çağrılabilir yollar (kökler dahil) 41'de kalır; üst-düzey slash
görünürlüğü 31 → 12'ye iner.

Bot geneli bağlamı: canlıda global 100 dolu + 22 guild taşması var.
Bu grubun tek başına −19'u taşmayı neredeyse kapatır; ama diğer
GRUP kartlarının da aynı hesabı yapması ve toplamın 100'ün altına
inmesi gerekir — nihai toplam, tüm gruplama belgelerinin
birleşiminden çıkar (bu belge yalnız kendi alanını taahhüt eder).

## 6. Uygulama notları (sonraki iş için, bu kartta yapılmadı)

1. **Kırılacak referanslar:** `Commands/economy.py` shop eşya
   açıklamalarındaki gömülü `/work`, `/slots`, `/farm plant`,
   `/perk color`, `/marry` metinleri (:38-60) ve `EPHEMERAL_COMMANDS`
   string anahtarları (:99-104) yeni yollara güncellenmeli. Testlerde
   komut adı arayan yerler (örn. slash-economy test paketi) taranmalı.
2. **`giveaway list` yetki boşluğu:** G3.4'te `kumiho_check` yok;
   grup kökü ve diğer altlar owner-check'li. Gruplama dışı bir
   gözlem — ayrı kart konusu olabilir (bu belge yalnız işaretler).
3. **Kök davranış değişiklikleri** (`/wallet`→balance, `/market`→
   shop, `/inventory`→inventory, `/farm`→status önerisi) uygulama
   PR'ında mevcut callback gövdelerinin köke taşınması demektir;
   `invoke_without_command=True` deseni perk/farm/giveaway'de zaten
   çalışıyor, yeni desen icat gerekmiyor.
4. **Kullanım istatistiği yokluğu:** İleride SIK/ORTA kararlarını
   veriyle sınamak için `bot_commands_registry`'ye sayaç kolonu ya da
   ayrı bir usage tablosu eklemek ayrı bir şema kartı gerektirir
   (kapsam dışı).

---
Yöntem: `Commands/economy.py` + `Commands/giveaways.py` AST taraması
(hybrid_command/hybrid_group/subcommand dekoratörleri), cooldown
değerleri decorator + DB UPDATE satırlarından, registry şeması
`main.py`'den. Kod değişikliği yok.

**Nihai Plan onayı (GRUP-2G, t_b85ade3f, 2026-12-12):** Bu belge nihai plan olarak işaretlendi; alan slotu değişmedi (31 → 12, −19 slot).
