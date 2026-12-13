# GRUP-4 — fun + nsfw + utils (+music) slash gruplama önerisi

Kapsam: `Commands/fun.py`, `Commands/nsfw.py`, `Commands/utils.py`. Bu bir
araştırma/belge kartıdır; ürün kodunda değişiklik yoktur, push/deploy yoktur.
Sayılar bu ağaçtaki koddan AST ile sayılmıştır (2026-12-12), tahmin değildir.

## 0. Yöntem ve kanıt proxy'leri

- Envanter: üç dosyadaki `@commands.command/group`, `@<grup>.command`,
  `@app_commands.command`, `app_commands.Group` ve `@<grup_slash>.command`
  dekoratörleri AST ile çıkarıldı; `name=` yoksa fonksiyon adı esas alındı.
- Kullanım sıklığı için DB'de komut-bazlı usage istatistiği **yok**:
  `core/`, `Commands/`, `main.py`, `Events/` içinde `usage_stats` /
  `command_usage` / `command_log` tablosu bulunmadı. `main.py:670`
  `bot_commands_registry` yalnızca komut adı/kategori/açıklama/erişim
  metadata'sıdır (sayım değil); web paneli bu tabloyu listeleme için okur
  (`web/api/main.py:1808`). Tek gerçek kullanım proxy'leri: prefix
  cooldown'ları, parametre sayısı/zorunluluğu, `guild_only`, owner-check,
  günlük tekrar (`iq`), DB'ye yazma (`ragepoints`) ve harici ağ çağrısı.
- Panel erişimi: `web/dashboard/src` içinde bu alanın komutlarına
  (8ball/coinflip/trivia/userinfo/avatar/nsfw/rage vb.) panel girişi yok;
  bulunan `avatar` geçişleri genel UI bileşenleridir, komut değildir.
  Yani hiçbir komut panelden kullanılmıyor — sınıflandırma panel yüküne
  değil, etkileşim şekline dayanır.
- Music: `Commands/` ve `main.py` içinde music/queue/şarkı komutu **yok**
  (0 eşleşme); bu alana eklenecek bir şey bulunmadı.
- Bağlam: repo genelinde AST ile yaklaşık **125 üst-düzey slash slotu**
  sayılıyor (hybrid + `app_commands.command` + `app_commands.Group`);
  100 global limiti zaten aşılmış durumda ve aşanlar `main.py` FINAL-3
  bloğuyla guild kapsamına taşınıyor (`main.py:508,633-653`,
  `bot._slash_overflow`, guild başına `tree.sync(guild=...)`). Bu alan
  tek başına limiti çözmez; 43 slot ile en büyük tekil katkı buradadır.

## 1. Mevcut envanter

### 1.1 `Commands/fun.py` (1976 satır)

Prefix (39 kayıt):
- Üst-düzey tekil komut: **35** —
  oyun/mizah çekirdeği (17): `8ball, say, joke, mock, love, howgay,
  howaustic, iq, meme, cat, dog, coinflip, roll, rps, choose, fact, trivia`;
  sosyal eylemler (18): `slap, hug, pat, kiss, cuddle, bite, punch, poke,
  lick, boop, tickle, wave, highfive, cry, laugh, blush, yeet, dance`.
- Grup girişi: **1** — `rage` (`commands.group`,
  `invoke_without_command=True`, alias `ragebait, rb`); grup gövdesi
  varsayılan "puan ver" eylemidir.
- Alt komut: **3** — `rage list|remove|set`.
- Alias'lar: `howautistic, meow, woof, cf, dice, choice` (slot değildir).

Slash (39 davranış, **36 üst-düzey slot**):
- `app_commands.command` üst-düzey: **35** (prefix'teki 35'in birebir
  aynısı; alias yok).
- `app_commands.Group` `rage`: **1 slot**, altında **4** alt komut:
  `ver, listele, sil, ayarla` (prefix gövdesindeki "ver" burada açık
  alt komuttur; prefix alt adları `list/remove/set` ile slash alt adları
  `listele/sil/ayarla` birbirinden farklıdır).

### 1.2 `Commands/nsfw.py` (159 satır)

Prefix (5 kayıt): grup `nsfw` (1, `invoke_without_command=True`) +
alt komut **4**: `bdsm, hentai, feet, rule34`. Hepsi aynı şaka yanıtını
(`HORNY_DONKEY_QUOTES`) döner.

Slash (4 davranış, **1 üst-düzey slot**): `app_commands.Group(name="nsfw",
nsfw=True)` + aynı **4** alt komut. Slash'ta grup gövdesi yoktur;
yalnızca `/nsfw <alt>` çalışır. Alt komutlar `guild_only` + `nsfw=True`.

### 1.3 `Commands/utils.py` (554 satır)

Prefix **6** / Slash **6 üst-düzey slot** (birebir aynı liste):
`ping, owners, banner, avatar, about, userinfo`.
Alias'lar (prefix): `owner, pfp, "profile picture", botinfo, stats, ui, whois`.
`banner/avatar/userinfo` slash'ta `guild_only`; hepsi `public` check'li.

### 1.4 Toplamlar (bu alan)

| Ölçü | fun | nsfw | utils | Toplam |
|---|---:|---:|---:|---:|
| Prefix kayıt (üst tekil + grup + alt) | 39 | 5 | 6 | **50** |
| Slash davranış (çağırılabilir yaprak) | 39 | 4 | 6 | **49** |
| Slash üst-düzey slot (100-limit birimi) | 36 | 1 | 6 | **43** |

Not: prefix/slash yaprak sayısı aynıdır (49'a karşı 50 kaydın farkı,
prefix `nsfw` grup gövdesinin ekstra bir davranışıdır). Sorun komut
çokluğu değil, **aynı davranışın 35'inin ayrı üst-düzey slash slotu
işgal etmesi**dir.

## 2. Öncelik sınıflandırması

Sınıflar: **SIK** = doğrudan slash kalır; **ORTA** = alt komut altına
girer; **NADIR** = tek giriş altında, embed ile döner.

Proxy özeti: prefix cooldown'ların neredeyse tamamı kullanıcı başına
5 sn (istisna `choose` 3 sn, `trivia` 10 sn); slash tarafta cooldown
yok. Panel erişimi yok (bkz. §0). `iq` gün-seed'li (`time // 86400` —
aynı gün aynı sonuç, yani günde bir kez sorulur). `say` owner-only.
`rage` alt komutları `ragepoints` tablosuna yazar. `meme/cat/dog/joke/
fact/trivia` harici ağ çağrısı yapar.

| Komut(lar) | Sınıf | Kanıt / gerekçe |
|---|---|---|
| `8ball` | SIK | Tek zorunlu metin parametresi; sohbet içi hızlı soru-cevap, panel/modal ek adım olurdu. |
| `coinflip, roll, rps, choose` | SIK | Parametre yok ya da tek seçim/sayı; 3-5 sn cooldown; anlık oyun döngüsü. |
| `meme, cat, dog` | SIK | Parametresiz tek atışlık medya; akışa panel girmez, doğrudan embed cevap. |
| `trivia` | SIK | `guild_only`, 15 sn etkileşimli döngü + 100 coin ödülü; alt komut seçimi döngü öncesi gereksiz gecikme. |
| `say` | SIK | Owner-only **eylem** (webhook ile mesaj); ayar/bilgi değil. Panel yapay gecikme + webhook riski ekler (ayrıca bkz. §4). |
| `ping` | SIK | Parametresiz sağlık kontrolü; tek tıkta gecikme cevabı istenen tipik kullanım. |
| `userinfo` | SIK | Moderatörün sık bakışı; `guild_only`, çok alanlı tek embed. Ayrı üst slotu haklı (bkz. §4 `/profil` notu). |
| Sosyal eylemler (18): `slap…dance` | ORTA | Hepsi aynı kalıp: tek `uye` parametresi + gif/embed. Birbirinden farkları yalnızca gövdededir; 18 ayrı slot israfı. |
| `howgay, howaustic, iq, love` | ORTA | "Ölçer" ailesi; hepsi `uye` (love'da ikinci üye) parametreli şaka ölçümü. `iq` gün-seed davranışı alt komutta aynen korunur. |
| `joke, fact, mock` | ORTA | Parametresiz rastgele içerik (joke/fact) ve tek metin parametresi (mock). Keşfedilebilirlik tek grup altında yeterli. |
| `rage ver, listele, sil, ayarla` | ORTA (zaten öyle) | Zaten tek `/rage` grubu altında; DB yazan eylemler olduğu için panel değil doğrudan parametre (§4). |
| `nsfw bdsm, hentai, feet, rule34` | NADIR (zaten öyle) | Zaten tek slot; şaka yanıtı, ephemeral, `nsfw=True`. Değişiklik önerilmez (§4). |
| `avatar, banner` | ORTA | İkisi de aynı şekil: isteğe bağlı `uye` + görsel embed. Birbirinin kardeşi; ayrı slot yerine ortak `/profil`. |
| `about, owners` | NADIR | Parametresiz, salt-okunur, nadiren bakılan bot bilgisi. Tek giriş altında embed yeterli; interaktif panel gerekmez. |

Sayı: SIK **12** + ORTA **31** + NADIR **6** = **49** yaprak:
12 doğrudan + 18 eylem + 4 ölçer + 3 rastgele + 4 rage + 2 profil
(ORTA 31) ve 4 nsfw + 2 bot (NADIR 6). nsfw ile rage zaten gruplu
olduğu için sınıfları bugünkü hâllerini doğrular; değişiklik
`etkilesim/olcu/rastgele/profil/bot` gruplarında ve 12 doğrudan
kalan komuttadır.

## 3. Gruplama tasarımı ve slot kazanımı

Önerilen üst-düzey yapı (7 grup + 12 doğrudan = **19 slot**):

| Yeni üst komut | Altında toplananlar | Eski slot | Yeni slot | Kazanç |
|---|---|---:|---:|---:|
| *(doğrudan kalır)* `8ball, coinflip, roll, rps, choose, meme, cat, dog, trivia, say, ping, userinfo` | — | 12 | 12 | 0 |
| `/etkilesim` | 18 sosyal eylem (`slap, hug, …, dance`) | 18 | 1 | **17** |
| `/olcu` | `howgay, howaustic, iq, love` | 4 | 1 | **3** |
| `/rastgele` | `joke, fact, mock` | 3 | 1 | **2** |
| `/rage` | `ver, listele, sil, ayarla` (mevcut) | 1 | 1 | 0 |
| `/nsfw` | `bdsm, hentai, feet, rule34` (mevcut) | 1 | 1 | 0 |
| `/profil` | `avatar, banner` | 2 | 1 | **1** |
| `/bot` | `about, owners` | 2 | 1 | **1** |
| **Toplam** | | **43** | **19** | **24** |

Dosya bazında: fun 36 → 14 (−22), nsfw 1 → 1 (0), utils 6 → 4 (−2).

Discord kısıtları: bir grup en fazla 25 alt komut alabilir; en kalabalık
grup `/etkilesim` 18 ile limitin altındadır. Alt komutlar üst-düzey
slot sayılmaz; yaprak davranış sayısı değişmez (49 → 49). Repo geneli
≈125 slot bu değişiklikle ≈101'e iner — bu alan tek başına 100 global
limitini kapatmaz, diğer grupların (economy/moderation vb.) kartlarıyla
birlikte kapatır. Kazanım yine de en büyüğüdür çünkü 43 slotun 22'si
fun içindeki aynı-kalıplı 18 eylemdir.

## 4. Grup başına tasarım kararı

İlke: üst komuta girince **doğrudan slash parametreleri** doldurulur
(alt komut + Discord'un yerleşik üye autocomplete'i); embed/panel
yalnızca cevabın kendisidir. İnteraktif panel (View/modal) bu alanda
hiçbir grupta önerilmiyor: panel, tek parametreli anlık eylemleri
(`slap`, `coinflip`) çok adımlı akışa çevirir ve modpanel'de görüldüğü
gibi her şeyi yavaşlatır — sık işler doğrudan kalmalıdır.

- **`/etkilesim <eylem> uye:`** — Doğrudan parametre. Her alt komutun
  kendi `uye` parametresi olur (Discord üye seçiciyi autocomplete ile
  verir); `slap`'in mevcut isteğe bağlı `sebep` parametresi yalnız
  kendisinde korunur. Panel/modal yok: bu komutların değeri anlık
  tepki vermesidir; üye seçmeli bir panel aynı işi 2-3 etkileşimde yapar.
- **`/olcu <olcum> uye: [uye2:]`** — Doğrudan parametre. `iq`'nun gün
  seed'i ve `love`'un ikinci üye parametresi alt komut bazında aynen
  yaşar. Panel yok: ölçüm tek cevaptır, üzerinde işlem yapılmaz.
- **`/rastgele <icerik> [mesaj:]`** — Doğrudan parametre; `joke/fact`
  parametresiz embed döner, `mock` metnini alır. Harici servis çağrısı
  aynen sürer.
- **`/rage <islem> uye: [miktar:]`** — Mevcut yapı korunur. `ver/sil/
  ayarla` DB'ye yazar; `uye + miktar` doğrudan doldurulmalı, çünkü
  panelde üye seç + modal, puan verme hızını düşürür ve yanlış üyeye
  yazma riskini artırır. `listele` salt-okunur embed; yine de aynı
  grupta alt komut olarak kalır (tutarlılık). Prefix tarafındaki
  `rage` grup gövdesi (varsayılan "ver") slash'ta zaten yoktur;
  öneri bunu değiştirmez. Not: prefix alt adları (`list/remove/set`)
  ile slash alt adları (`listele/sil/ayarla`) uyumsuzdur — göçte
  slash adları korunmalı, prefix aynen kalmalıdır.
- **`/nsfw <kategori>`** — Mevcut yapı korunur, değişiklik yok.
  `nsfw=True` grup bayrağı ve `guild_only` alt komutlarda kalır; yanıt
  ephemeral şaka embed'i. Tek bir `kategori:` choices parametresine
  indirmek slot kazandırmaz (zaten 1 slot) ve keşfedilebilirliği
  azaltır; alt komutlar kalır.
- **`/profil <gorsel> uye:`** — Doğrudan parametre. `avatar/banner`
  aynı şekilli tek embed cevabıdır. `userinfo` buraya alınmaz ve
  doğrudan kalır: mod araçlarında en sık kullanılanı odur ve çok
  alanlı çıktısı `/profil` görsel ailesinden farklı bir niyettir;
  karıştırma riski slot kazancından (1) ağır basar.
- **`/bot <bilgi>`** — **NADIR tek girişi**: `about|owners` alt komutları
  doğrudan embed döner; interaktif panel açılmaz. Gerekçe: ikisi de
  parametresiz ve salt-okunur; panelin taşıyacağı durum yoktur, tek
  kazanç butonlar olurdu ve o da gecikme ekler. (automod gibi nadir
  ayarların tek giriş altında toplanması deseninin bu alandaki
  karşılığı budur; ama burada bile panel yerine alt komut+embed
  yeterlidir çünkü ayar yazma yoktur.)
- **Doğrudan kalan 12** — Hepsi 0-1 parametreli ve anlık: oyunlar
  (`coinflip/roll/rps/choose`), tek-atış medya (`meme/cat/dog`),
  metin parametreli `8ball`, etkileşim döngülü `trivia`, owner eylemi
  `say`, sağlık `ping`, mod bakışı `userinfo`. Bunlara alt komut
  adımı eklemek kazanç sağlamaz (grup zaten 1 slot isterdi).

Prefix tarafı bu öneriden **etkilenmez**: 50 prefix kaydı ve alias'lar
aynen kalır; gruplama yalnızca slash temsilini değiştirir. Uygulamada
(sonraki kartta) slash gövdeleri hybrid'e çevrilirken bu yapı hedef
alınabilir; bu belge kod değişikliği içermez.

## 5. Sonuç tablosu

| | Önce | Sonra | Fark |
|---|---:|---:|---:|
| fun üst-düzey slash slot | 36 | 14 | −22 |
| nsfw üst-düzey slash slot | 1 | 1 | 0 |
| utils üst-düzey slash slot | 6 | 4 | −2 |
| **Alan toplamı (üst slot)** | **43** | **19** | **−24 (%56)** |
| Slash yaprak davranış | 49 | 49 | 0 |
| Prefix kayıt | 50 | 50 | 0 |
| Repo geneli ≈ üst slot (AST) | ≈125 | ≈101 | −24 |

Risk notları: (1) `/slap` gibi doğrudan adlara alışmış kullanım
`/etkilesim slap` olur — prefix aynı kaldığı için `f.slap` yolu
korunur. (2) `say` owner-check'i ve `trivia`'nın `guild_only` +
`wait_for` döngüsü doğrudan kalmaya devam ettiği için etkilenmez.
(3) `nsfw=True` bayrağı grupta korunmazsa içerik uyarısı kaybolur —
grup tanımında sabit kalmalıdır.

## 6. Nihai Plan onayı

- Alan slotu değişmedi: bu belgedeki plan aynen geçerlidir
  (**43 → 19 üst-düzey slash slotu**, −24; yaprak davranış 49 sabit,
  prefix 50 kayıt aynen kalır).
- `/etkilesim`'den doğrudan bırakma önerisi **kullanıcı tarafından
  reddedildi**; mevcut plan aynen kalacak — 18 sosyal eylem
  `/etkilesim` altında toplanmaya devam edecek, §3–§4'teki gruplama
  ve doğrudan kalan 12 komut değişmeyecektir.

**Nihai Plan onayı:** GRUP-4 fun+nsfw+utils slash gruplaması bu belge hâliyle nihai plandır (43→19 slot); `/etkilesim`'den doğrudan bırakma önerisi kullanıcı tarafından reddedildi, mevcut plan aynen kalmaktadır.
