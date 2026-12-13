# GRUP-3: leveling + özel ses — slash gruplama önerisi

Kapsam: `Commands/leveling.py` (rankpanel, level grubu) + `Commands/private_voice.py`.
Tür: ARAŞTIRMA + öneri. Bu kartta ürün kodu değişmedi; tek çıktı bu belgedir.

**Sayım yöntemi (kanıt):** Envanter bu worktree'nin dosyalarından DEĞİL,
`git show main:<dosya>` çıktısından sayıldı. Gerekçe: bu dal `main`'in 263
commit gerisinde ve `main`'de fazladan prefix-only `carpanpanel` komutu var
(aşağıda). Dekoratörler `main` sürümlerinde grep/AST ile tek tek döküldü.
Satır numaraları `main` sürümüne aittir (leveling.py 1956 satır, pv 873 satır).

Slot kuralı hatırlatma: Discord limiti (global 100 + guild'e taşan 22,
toplam üst-düzey 122) yalnızca **üst-düzey** slash komutlarını sayar; alt
komutlar/gruplar üst slot yemez. Hybrid komut prefix'te de aynı isimle
çalışır (alias'lar slot yemez). Dolayısıyla "slot kazanımı" ancak üst-düzey
komutları birleştirerek/kaldırarak olur; alt komut düzenlemek slot kazandırmaz,
yalnızca yazım derinliğini kısaltır. Repo toplamı zaten 122/122 dolu
(`tests/test_slash_global_limit.py` GLOBAL 100 + taşma = 122'yi sabitler;
`main.py` FINAL-3 taşma mekanizması).

---

## 1) MEVCUT ENVANTER (main ref'inden sayıldı)

### 1.1 `Commands/leveling.py` — üst-düzey slash slotu: 5

| # | Slash yolu | Prefix yolu | Tip | Yetki | Cooldown | Satır (main) |
|---|---|---|---|---|---|---|
| 1 | `/rank [üye]` | `rank` | hybrid_command | `public` | 1/5sn user | 751 |
| 2 | `/rankpanel` | `rankpanel` (alias `rank_panel`) | hybrid_command | `public` | 1/5sn user | 791 |
| 3 | `/level` (grup, çıplak çağrıda setup paneli) | `level` | hybrid_group | (alt komutlarda) | — | 820 |
| 4 | `/leaderboard_xp` | `leaderboard_xp` (+4 alias) | hybrid_command | `public` | 1/5sn user | 1247 |
| 5 | `/leaderboard_voice` | `leaderboard_voice` (+5 alias) | hybrid_command | `public` | 1/5sn user | 1273 |

Prefix-only üst komut (slash slotu YEMEZ):

| # | Slash | Prefix (`f.`) | Tip | Yetki | Satır |
|---|---|---|---|---|---|
| 6 | — | `carpanpanel` (alias `multiplierpanel`, `carpan_panel`) | `@commands.command` | `owner` | 1001 (yalnız `main`'de) |

### 1.2 `/level` alt komutları — 15 yaprak (+2 ara grup başlığı)

Üst slot yemezler. `/level` çıplak çağrı LevelSetupView panelini açar
(§4). İki ara grup (`channel`, `xp_rate`) çıplak çağrıda bilgi embed'i verir.

| Grup | Yaprak alt komutlar (slash = prefix) | Yetki notu |
|---|---|---|
| Ödül | `reward_add`, `reward_remove`, `reward_list` | owner + `default_permissions(administrator)` |
| Çarpan | `multiplier_add`, `multiplier_remove`, `multiplier_list` | owner + admin |
| Muafiyet | `ignore_add`, `ignore_remove` | owner + admin |
| Duyuru kanalı | `channel set`, `channel remove` (derinlik 2) | owner + admin |
| XP aralığı | `xp_rate set` (derinlik 2) | owner + admin |
| Kişisel görünüm | `rank_bg`, `rank_color` | **public** (admin grubunun içinde — tutarsızlık, §2) |
| Manuel XP | `add`, `remove` | admin (`has_permissions` + default_permissions) |

Yaprak sayısı: 3+3+2+2+1+2+2 = **15**. Ara grup başlığı: 2 (`channel`, `xp_rate`).

### 1.3 `Commands/private_voice.py` — üst-düzey slash slotu: 1

| # | Slash yolu | Prefix yolu | Tip | Yetki | Satır (main) |
|---|---|---|---|---|---|
| 1 | `/oda-kurulum` | `oda-kurulum` (alias `oda`) | hybrid_command | `owner` (`kumiho_check(default_access="owner")`) | 536 |

Alt komutu YOK (0). Oda eylemlerinin hiçbiri komut değil; hepsi kanal-içi
kalıcı panelde (`PrivateVoiceView`, `timeout=None`, oda oluşunca otomatik
gönderilir, sahip-dışı `interaction_check` ile reddedilir):

- Sahip paneli — **9 aksiyon**: Kilitle, Gizle, İsim Değiştir (modal),
  Kişi Limiti (modal), Ses Kalitesi, Üye Çıkar (select), Odayı Devret
  (select) + Whitelist select + Banlist select.
- Yönetici paneli — **2 aksiyon**: "Oda Durumunu Çek" (master embed'deki
  buton → durum embed'i) ve ordaki "Odayı Zorla Sil".
- `/oda-kurulum` gövdesi `Commands/administration/setup.py:VoiceSetupView`
  panelini açar (hub/kategori select'leri + Kaydet/Hızlı Kurulum/Sıfırla).

### 1.4 Toplamlar (iki dosya)

| Kalem | Sayı |
|---|---|
| Üst-düzey slash slotu (limit payı) | **6** (5 leveling + 1 private_voice) |
| Slash ile çağrılabilir yollar | **23** (leveling 22: 4 tekil + /level çıplak + 15 yaprak + 2 ara grup çıplak; pv 1) |
| Prefix ile çağrılabilir yollar | **24** (slash 23 + prefix-only `carpanpanel`) |
| `/level` yaprak alt komutu | 15 |
| Panel aksiyonu (komut değil) | leveling RankPanelView 8 buton + LeaderboardView 3 sayfalama; pv sahip 9 + admin 2 |

Alias'lar sayıma dahil değildir (tek yol, birden çok yazım).

## 2) SINIFLANDIRMA — kanıtlı proxy'lerle

**DB usage istatistiği: YOK.** Kodda komut kullanım sayacı arandı
(`command_usage`/`usage_stats`/`command_stats`): bulunamadı; DB'de komut
envanteri tablosu (`bot_commands_registry`, main.py) var ama o registry'dir,
kullanım sayacı değil. Worktree'de `.db` dosyası da yok. Bu yüzden
sınıflandırma aşağıdaki **kod proxy'lerine** dayanır (hepsi §1'de kanıtlı):

- **Cooldown varlığı/süresi:** 5sn'lik user cooldown = "sık tekrar beklenen
  okuma komutu"; cooldown olmaması ya nadir ayar ya da ceiling'in başka
  yerde olduğu anlamına gelir.
- **Yetki katmanı:** `public` = herkesin günlük işi; `owner`+admin =
  kurulum/ayar (nadir).
- **Eylem vs ayar:** kart/sıralama göstermek (okuma) sık; DB'ye yazan
  `*_add/*_set` ayarları nadir.
- **Panelden erişim var mı:** aynı iş panele butonla da bağlıysa slash
  giriş noktası tek başına değer taşımaz (kopya giriş).
- **Ephemeral/görünürlük:** `/rank` ve liderlik public (`ephemeral=False`,
  sohbete kart basılır) = vitrin işi; ayarlar ephemeral.

| Komut | Sınıf | Gerekçe (proxy) |
|---|---|---|
| `/rank` | **SIK** | public, 5sn cooldown (tekrar çağrı tasarımı), public kart çıktısı, parametresiz/1 parametreli hızlı doldurma. XP kazanımı komutsuz listener'da; `/rank` onun okuma ucu. |
| `/leaderboard_xp`, `/leaderboard_voice` | ORTA | public + 5sn cooldown ama `/rank`'ten seyrek bakılır; parametresiz, ikisi de aynı sayfalama view'ını kullanır (yalnızca sorgu farklı — kodda tek `_leaderboard_view` ikisini de besler). |
| `/level add`, `/level remove` | ORTA | admin eylemi, parametreli (üye+miktar). Panel kopyaları var (RankXpModal, setup XPManageModal) ama slash parametre doldurma + autocomplete modal onay adımından hızlı. |
| `/level rank_color` | ORTA (kozmetik) | public ama admin grubunda; panel kopyası var (RankColorModal). Sık değil, yine de tek parametreli hızlı iş. |
| `/level rank_bg` | NADIR | 10sn cooldown, her çağrıda tek kullanımlık 15dk'lık web token üretir; kozmetik. |
| `/level reward_*`, `multiplier_*`, `ignore_*`, `channel set/remove`, `xp_rate set` (11 yaprak) | NADIR (ayar) | owner+admin default_permissions, DB ayarı yazar; panel kopyaları setup panelinde (ödül/çarpan ekleme butonları, kanal/ignore select'leri) zaten var. |
| `/rankpanel` | NADIR (panel girişi) | Kendisi iş yapmaz, panel açar. 8 butonunun 8'i de başka birincil yola bağlı (§3.2 tablosu) — saf kopya giriş noktası. |
| `carpanpanel` (prefix-only) | NADIR (panel girişi) | `multiplier_remove`'un panel kopyası; slash slotu yemez ama ikinci giriş noktasıdır. |
| `/oda-kurulum` | NADIR (kurulum) | owner-only, tek seferlik sistem kurulumu; gövde zaten panel açar. |
| Oda paneli aksiyonları (9 sahip + 2 admin) | **SIK ama panelde kalmalı** | Oda açıken tekrarlanan işler (kilitle/gizle/at/isim) — fakat bağlam kanalın kendisi; panel `timeout=None` kalıcı ve kanal embed'ine gömülü. Slash olsalar kanal parametresi + sahiplik denetimi isterdi. |

## 3) GRUPLAMA TASARIMI

### 3.1 Önerilen üst-düzey ağaç (6 slot → 4 slot)

```
ÖNCE (6 üst slot)                SONRA (4 üst slot)
─────────────────                ──────────────────
/rank                ───────►    /rank                       (SIK, aynen)
 /rankpanel          ── KALDIR   (panel 0 slotla /level çıplak üye akışına bağlanır, §4.2)
 /level (grup)       ───────►    /level (grup)               (15 yaprak aynen, §3.3 düzeltmesiyle indeksi kısalır)
/leaderboard_xp      ──┐
                      ├──►       /leaderboard xp | voice    (ORTA, 2 slot → 1 slot)
 /leaderboard_voice   ─┘
/oda-kurulum         ───────►    /oda-kurulum                (NADIR, aynen: tek giriş paneli)
carpanpanel (prefix)── KALDIR   (prefix yolu; multiplier_remove altında kalır)
```

**Kazanım: 2 üst slot** (rankpanel + liderlik birleşmesi). Repo toplamı
122/122 dolu olduğundan bu 2 slot global havuza/taşma baskısına nefes olur;
yeni komut eklemek isteyen diğer gruplara (örn. yeni panel çekirdekleri)
2 slotluk yer açar. Bundan fazlası bu alanda dürüstçe çıkmaz: zaten
`/level` altındaki 15 yaprak slot yemiyor, `/oda-kurulum` tek slot ve
kurulum paneline tek giriş.

Reddedilen alternatifler:
- `/rank`'ı `/level rank` alt komutuna indirmek: 1 slot daha kazandırır ama
  SIK vitrin komutunu admin-grubu isminin altına gömer; üyenin zihnindeki
  ilk komut `/rank`. Kabul edilmedi.
- `/rankpanel`'i tutup `rank_bg`/`rank_color` yapraklarını silmek: 0 slot
  kazandırır (yapraklar bedava), keşfedilebilirliği korur ama tasarruf
  vermez. Slot gerekçesiyle kabul edilmedi; keşif kaybı §4.2'deki üye
  akışıyla kapatılıyor.
- Oda aksiyonlarını (kilitle/gizle/...) slash'a çıkarmak: +9 slot ister,
  bağlamı (açık oda) parametreyle taşımak zorunda kalır. Kabul edilmedi.

### 3.2 `/rankpanel` kaldırılırsa 8 butonun SIK/ORTA karşılıkları

RankPanelView (main:1651+) butonları tek tek birincil yola eşlenir:

| Panel butonu | Birincil yol (kaldıktan sonra) | Karşılık sınıfı |
|---|---|---|
| 🎖️ Rank Kartım | `/rank` | SIK |
| 📊 XP Durumum | `/rank` (kart embed'inde XP ilerlemesi) | SIK |
| 🏆 Liderlik Tablosu | `/leaderboard xp` | ORTA |
| 🎨 Renk Değiştir | `/level rank_color` | ORTA |
| 🖼️ Arkaplan Yükle | `/level rank_bg` | NADIR |
| 🎁 Rol Ödülü Ekle (admin) | `/level reward_add` | NADIR ayar |
| ⚡ XP Ekle / ➖ XP Çıkar (admin) | `/level add` / `/level remove` | ORTA |

Yetene kaybı yok: panel yalnızca ikinci bir giriş noktasıydı.

### 3.3 `/level` içi düzeltmeler (slot kazandırmaz, yazımı kısaltır)

- `channel` ve `xp_rate` ara gruplarını düzleştir: `channel_set`,
  `channel_remove`, `xp_rate_set` tek seviye yaprak olarak. Gerekçe:
  diğer 12 yaprak tek seviyeliyken bu 3'ünün iki token istemesi tutarsız;
  ara grupların çıplak çağrı bilgilendirmesi (2 embed) de kalkar.
  Slot etkisi 0, keşif etkisi sıfırdan küçük değil ama kullanıcıya maliyet
  de sıfır (aynı komutlar, kısa yol).
- `rank_bg`/`rank_color`'ın public olması admin grubunda kalış gerekçesiyle
  çelişiyor; grup politikası olarak ya bunlar `/level`'den çıkarılır ya da
  `/level` çıplak çağrısı üye akışına da açılır (§4.2). Öneri: kalırlar,
  üst grubun adı "seviye sistemi" — kişisel görünüm de sistemin parçası;
  fakat `kumiho_check("public")` aynen korunur, adminlik bu iki yaprağa
  bulaşmaz (zaten öyle).

## 4) HER GRUP İÇİN TASARIM KARARI (parametre mi, panel mi?)

### 4.1 `/rank` — doğrudan slash parametreleri (panel YOK)

Üye komuta girer, `üye` parametresini (boş = kendisi) doldurur, kart basılır.
Neden: SIK sınıf. Panelden açmak 2 tıklama + 180sn timeout demek; slash
parametre doldurma native autocomplete ile tek hareket. Public çıktı
(`ephemeral=False`) sohbet vitrini olduğu için panelin ephemeral
kapsaması da istemez.

### 4.2 `/leaderboard` ve RankPanel — alt komut doğrudan, panel yalnızca sonuç görünümü

- `/leaderboard xp|voice`: alt komut seçilir, parametre yok; sonuç
  `LeaderboardView` sayfalama panelidir — **bu bir giriş paneli değil,
  sonuç görünümüdür** (önceki/sonraki/Beni Bul butonları liste üstünde).
  Girişin kendisi slash'ta kalır; modpanel tarzı her şeyi tek panele
  toplamak burada liderlik bakmayı yavaşlatırdı.
- Çıplak `/level`: mevcut davranış (admin setup paneli) korunur; panel
  NADIR ayarların keşfi için doğru araç. **Faz-2 önerisi:** admin olmayan
  kullanıcı `/level` yazarsa RankPanelView açılır (koşul: guild_permissions).
  Böylece kaldırılan `/rankpanel`'in keşif değeri 0 yeni slotla taşınır ve
  üye panelindeki renk/arkaplan kısayolları kaybolmaz. (Admin paneli ile
  üye paneli aynı üst komutun iki yüzü; kullanıcıya göre değişmesi
  invoke_without_command gövdesinde tek koşulla olur — tasarım kararı bu
  kartta kodlanmaz, uygulanırsa ayrı kart.)

### 4.3 `/level` yaprakları (ayarlar) — doğrudan alt komut parametreleri

Her yaprak kendi parametrelerini doldurur (rol/kanal/üye native seçimleri,
seviye/çarpan/miktar sayıları). Neden panel değil: (1) ayarlar tek tek ve
idempotent; panel Kaydet/Hızlı/Sıfırla akışı toplu kurulum için iyi ama
tek ayar değiştirmek için yavaş; (2) `default_permissions(administrator)`
slash'ta görünür, paneldeki yetki görünmez; (3) panel kopyaları
(LevelSetupView select/modal'ları, `carpanpanel` akışı) zaten ikinci yol
olarak **kalabilir** — ama `carpanpanel` gibi ayrı giriş komutları
kaldırılır, panel yolları mevcut panel gövdelerinin içinden beslenir.
XP `add/remove` özellikle panel-only yapılmamalı: modal+onay iki aşamalı
ve hata yüzeyi geniş; parametreli slash tek aşama.

### 4.4 `/oda-kurulum` — tek giriş, embed/panel açar (mevcut davranış aynen)

Kurulum NADIR ve owner işi; gövde VoiceSetupView paneli açıyor, slash'a
yeni parametre eklenmez. Reddedildi: `/oda kurulum` grubu (aynı 1 slot,
fazladan token). Oda içi 9 sahip + 2 admin aksiyonu **slash'a hiç
çıkarılmaz**: panel zaten odanın içinde, kalıcı (`timeout=None`), bağlam
`interaction.channel`, sahiplik `interaction_check`'te. Bunlar SIK işlerin
"panelde kalması" kuralının kanonik örneği: kanal bağlamı parametreyle
taşınamaz.

## 5) SONUÇ TABLOSU

| | Önce | Sonra | Delta |
|---|---|---|---|
| leveling üst slash slotu | 5 | 3 (`rank`, `leaderboard`, `level`) | −2 |
| private_voice üst slash slotu | 1 | 1 (`oda-kurulum`) | 0 |
| **Alan toplam üst slot** | **6** | **4** | **−2** |
| Slash yolları | 23 | 20 (rankpanel −1, liderlik üstleri yaprağa indi 0 net, ara grup çıplakları −2, /level çıplak korunur)* | −3 yol |
| Prefix yolları | 24 | 20 (carpanpanel −1, rankpanel yolu −1, ara grup çıplakları −2)* | −4 yol |
| `/level` yaprak | 15 | 15 (3'ü düzleşti) | 0 |
| Repo toplam üst (100 global + taşma) | 122/122 | 120/122 | 2 slot nefes |

\* Yol hesabı: `/leaderboard_xp` + `/leaderboard_voice` üstleri
`/leaderboard xp|voice` iki yaprağı olur (yollar aynı sayıda kalır).
Kayıp yollar: `/rankpanel`, `/level channel` çıplak, `/level xp_rate`
çıplak; prefix'te ayrıca `carpanpanel`. Hiçbiri birincil yetenek taşımaz
(§3.2, §4.3).

**Uygulama sırası önerisi** (bu kart kapsamı dışı, kod değişikliği yok):
1) `/leaderboard` grubu + eski iki komutu alias/prefix uyumluluğuyla emekliye al;
2) `/rankpanel` üstünü kaldır, §4.2 üye-akış koşulunu ekle;
3) `channel`/`xp_rate` aflatleştirme;
4) `carpanpanel` prefix girişini kaldır (panel akışı setup gövdesi içinden sürsün);
5) `tests/test_slash_leveling.py` + `tests/test_slash_ozel_ses.py` eşliği +
   global limit testi (122 sabiti 120'ye güncellenir) ile doğrula.

---
**Nihai Plan onayı (GRUP-3G, t_6d01d961, 2026-12-12):** Bu belge leveling + özel ses alanı için nihai plan olarak işaretlenmiştir; alan üst slash slotu değişmedi (**6 → 4**, §3.1 ve §5). Uygulama ayrı kod kartlarıyla yapılır; bu onay ürün kodunu değiştirmez.
