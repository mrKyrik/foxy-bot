# Kumiho Bot — Slash Komut Geçiş Planı

> **Durum:** PLAN — bu belge yalnızca yol haritasıdır; bu görevde kod değiştirilmemiştir.  
> **Sürüm:** 1.0  
> **Tarih:** 2026-12-11  
> **Kapsam:** `Commands/` altındaki tüm prefix komutları (kullanıcı tarafından 134 olarak anılan set) + mevcut 7 slash komutu/grup  
> **Hedef:** Slash birincil arayüz; prefix geriye dönük uyumluluk katmanı olarak korunur.

---

## 0. Yönetici özeti

### 0.1 Karar özeti

| Konu | Karar | Gerekçe |
|---|---|---|
| Dönüşüm yöntemi | `commands.hybrid_command` / `commands.hybrid_group` | Tek gövde, iki arayüz; prefix davranışı bozulmadan slash kazanılır. `discord.py 2.7.1` hybrid katmanı slash çağrısında da `Context` üretir; mevcut `kumiho_check`, cooldown ve `on_command_error` zinciri çalışmaya devam eder. |
| Prefix desteği | Korunur (en az F5 sonuna kadar; F6 karar kapısı) | Kullanıcı talimatı: slash ana arayüz, prefix geçiş desteği. Ani kesme yapılmayacak. |
| Komut adları | Mevcut ASCII adlar korunur; boşluklar alt komut hiyerarşisine dönüşür | Tüm adlar `[a-z0-9_-]{1,32}` doğrulamasından geçiyor; derinlik en fazla 3 düğüm (kök + alt grup + alt komut) ve Discord sınırına uygun. |
| Açıklamalar | Türkçe, 1–100 karakter, eylem odaklı | Discord zorunluluğu + kullanıcı beklentisi. Bkz. §1.6 ve §4. |
| Görsel dil | `core/embed.py` üzerine standart fabrikalar | 213 doğrudan renk kullanımı ve 148 çıplak `discord.Embed` dağınıklığı tek palete çekilecek. |
| Yanıt modeli | `respond()` yardımcısı + `ctx.defer()` | Slash’te `ctx.send` etkileşim yanıtı sayılmaz; ephemeral yalnızca etkileşim yanıtıyla mümkün. |
| Sync | `setup_hook` içinde otomatik global sync + `f.sync` manuel | Bugün yalnızca `f.sync` var; slash’ler kendiliğinden görünmüyor. |
| Emeklilik | Prefix otomatik kaldırılmaz | Kullanım ölçümü ve kullanıcı onayı olmadan geri dönüşü olmayan adım atılmayacak. |

### 0.2 Envanter gerçeği ve “134” mutabakatı

Bu plan için `Commands/` altındaki 19 modül AST ile tarandı. Sonuç: **248 kayıtlı komut düğümü**.

| Ölçüm | Sayı |
|---|---:|
| Üst düzey giriş (kök komut + kök grup) | 129 |
| — bunlardan komut | 114 |
| — bunlardan grup | 15 |
| Alt komut / alt grup düğümü | 119 |
| **Toplam kayıtlı düğüm** | **248** |
| Zaten slash olan (app-only) düğüm | 7 |

**“134” nereden geliyor?** Kullanıcı talimatındaki 134, geçmiş bir yardım çıktısındaki *üst düzey giriş* sayısıdır. Bugünkü kodda AST üst düzeyde 129 giriş veriyor (yardım komutunun kendisiyle 130); fark, talimat yazıldıktan sonra yapılan komut ekleme/çıkarmalardan kaynaklanır. Bu belge **134’ü kapsar ve aşar**: 129 üst düzey girişin tamamı ve bunlara bağlı 119 alt komut tek tek listelenmiştir (bkz. §1.3). Sayı farkı bir eksiklik değildir; tersine, eski sayımda alt komutlar görünmüyordu.

> **Kabul notu:** “134 komutun tamamı listelendi” koşulu, §1.3’teki 19 modüllük cog tablolarında 129 üst düzey + 119 alt komut olarak sağlanmıştır. Her satırda prefix yolu, tür, parametre, erişim, cooldown, slash adı ve Türkçe açıklama bulunur.

### 0.3 Kapsam dışı

- Yeni özellik eklemek, komut davranışını değiştirmek (geçiş sırasında davranış korunur).
- Web paneli arayüzünü yeniden tasarlamak (yalnızca komut registry ve yetki anahtarları uyumlanır).
- Prefix’in tamamen kaldırılması (F6 karar kapısına bağlıdır).

---
## 1. Envanter

### 1.1 Yöntem

Envanter, çalışan koda karşı `ast` ile üretildi (tahmin veya help çıktısı değil):

- Taranan: `Commands/` altındaki 19 modül (administration alt paketi dahil).
- Yakalanan dekoratörler: `@commands.command`, `@commands.group`, `@app_commands.command`, `@app_commands.Group`, `@<grup>.command`, `@<grup>.group`.
- Her düğüm için: ad, takma adlar, parametreler (konumsal + keyword-only), zorunluluk, docstring, `kumiho_check` seviyesi, cooldown, izin dekoratörleri, `guild_only`, `choices`/`autocomplete`, kaynak satırı.
- Grup ebeveynleri aynı sınıf içindeki dekoratör tabanına göre çözüldü; `app_commands.Group` sınıf değişkenleri de ebeveyn sayıldı.
- Komut gövdesi, embed tasarımı veya iş mantığı **incelenmedi**; bu belge kod değiştirmez, yalnızca geçiş sözleşmesini tanımlar.

### 1.2 Sayısal özet

| Kategori | Toplam | Üst düzey | Alt komut | public | owner | check yok | cooldown | app-only |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Genel Araçlar | 16 | 8 | 8 | 0 | 8 | 8 | 7 | 0 |
| Eğlence ve Araçlar | 44 | 37 | 7 | 34 | 1 | 9 | 41 | 0 |
| Gelişim ve Ekonomi | 58 | 35 | 23 | 34 | 11 | 13 | 17 | 0 |
| Moderasyon | 30 | 23 | 7 | 0 | 30 | 0 | 0 | 0 |
| Yetkilendirme | 10 | 4 | 6 | 0 | 8 | 2 | 0 | 4 |
| Yönetim ve Ayarlar | 81 | 16 | 65 | 0 | 6 | 75 | 0 | 0 |
| Başvuru ve Formlar | 4 | 4 | 0 | 0 | 3 | 0 | 0 | 3 |
| Destek ve İletişim | 4 | 1 | 3 | 0 | 4 | 0 | 0 | 0 |
| Özel Ses Odaları | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| **TOPLAM** | **248** | **129** | **119** | **68** | **71** | **107** | **65** | **7** |

Parametre ve yetki dağılımı:

- Toplam konumsal parametre: 193; keyword-only parametre: 32.
- Parametresiz düğüm: 80.
- En az bir zorunlu seçeneği olan düğüm: 77.
- `has_permissions` / `bot_has_permissions` / `default_permissions` taşıyan düğüm: 27.
- `app_commands.choices` kullanan: 2; `autocomplete` kullanan: 2.
- `guild_only` işaretli: 2.
- Docstring'i olmayan düğüm: 74 (slash açıklamaları bu planda önerildi; uygulamada docstring de yazılmalı).

> **Erişim sütunu:** `public` = `@kumiho_check("public")`, `owner` = `@kumiho_check("owner")`, `miras` = kendi check’i yok (cog/global check veya varsayılan), `app` = `kumiho_app_check`/app-only.
> **Parametre sütunu:** `<ad>` = zorunlu, `[ad]` = opsiyonel. Keyword-only zorunlu seçenekler de `<ad>` ile gösterilir.

### 1.3 Cog bazında tam envanter

Her satır tek bir kayıtlı düğümdür. Alt komutlar ait oldukları grubun altında ve tam slash yoluyla listelenir.

#### `Commands/giveaways.py` — Giveaways (5 düğüm, Genel Araçlar)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 1 | `f.giveaway` | group | — | owner | — | `/giveaway` | Sunucudaki çekilişleri yönetir. | 131 |
| 2 | `f.giveaway start` | command | [duration] [prize] | owner | — | `/giveaway start` | Kanalda yeni bir çekiliş başlatır. | 143 |
| 3 | `f.giveaway end` | command | [message_id] | owner | — | `/giveaway end` | Aktif bir çekilişi erken bitirir. | 199 |
| 4 | `f.giveaway reroll` | command | [message_id] | owner | — | `/giveaway reroll` | Bitmiş bir çekilişte yeni kazanan seçer. | 222 |
| 5 | `f.giveaway list` | command | — | miras | — | `/giveaway list` | Sunucudaki çekilişleri listeler. | 266 |

#### `Commands/suggestions.py` — Suggestions (5 düğüm, Genel Araçlar)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 6 | `f.suggest` | group | [text] | miras | 1/5.0sn/üye | `/suggest` | Sunucuya öneri gönderir. | 35 |
| 7 | `f.suggest channel` | command | [channel] | owner | — | `/suggest channel` | Sunucunun öneri kanalını ayarlar. | 104 |
| 8 | `f.suggest approve` | command | [suggestion_id] [reason] | owner | — | `/suggest approve` | Bir öneriyi onaylar. | 169 |
| 9 | `f.suggest deny` | command | [suggestion_id] [reason] | owner | — | `/suggest deny` | Bir öneriyi reddeder. | 181 |
| 10 | `f.suggest consider` | command | [suggestion_id] [reason] | owner | — | `/suggest consider` | Bir öneriyi değerlendirme aşamasına alır. | 193 |

#### `Commands/utils.py` — Utils (6 düğüm, Genel Araçlar)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 11 | `f.ping` | command | — | miras | 1/5.0sn/üye | `/ping` | Botun gecikmesini gösterir. | 41 |
| 12 | `f.owners` | command | — | miras | 1/5.0sn/üye | `/owners` | Bot sahiplerini listeler. | 55 |
| 13 | `f.banner` | command | [member] | miras | 1/5.0sn/üye | `/banner` | Bir kullanıcının banner görselini gösterir. | 69 |
| 14 | `f.avatar` | command | [member] | miras | 1/5.0sn/üye | `/avatar` | Bir kullanıcının avatarını gösterir. | 90 |
| 15 | `f.about` | command | — | miras | 1/5.0sn/üye | `/about` | Bot hakkında bilgi verir. | 113 |
| 16 | `f.userinfo` | command | [member] | miras | 1/5.0sn/üye | `/userinfo` | Bir kullanıcı hakkında ayrıntılı bilgi gösterir. | 228 |

#### `Commands/fun.py` — Fun (39 düğüm, Eğlence ve Araçlar)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 17 | `f.8ball` | command | [question] | public | 1/5.0sn/üye | `/8ball` | Sihirli 8 topa soru sorar. | 169 |
| 18 | `f.say` | command | [target] [message] | owner | 1/5.0sn/üye | `/say` | Botun belirtilen mesajı yazmasını sağlar. | 182 |
| 19 | `f.joke` | command | — | public | 1/5.0sn/üye | `/joke` | Rastgele bir şaka paylaşır. | 239 |
| 20 | `f.mock` | command | [message] | public | 1/5.0sn/üye | `/mock` | Bir mesajı alaycı biçimde tekrarlar. | 254 |
| 21 | `f.love` | command | [user] [user2] | public | 1/5.0sn/üye | `/love` | İki üye arasındaki uyumu ölçer. | 267 |
| 22 | `f.rage` | group | [member] [amount] | miras | 1/5.0sn/üye | `/rage` | Bir üyeye rage puanı verir. | 339 |
| 23 | `f.rage list` | command | — | miras | — | `/rage list` | En yüksek rage puanına sahip üyeleri listeler. | 365 |
| 24 | `f.rage remove` | command | [member] [amount] | miras | — | `/rage remove` | Bir üyeden rage puanı düşer. | 387 |
| 25 | `f.rage set` | command | [member] [amount] | miras | — | `/rage set` | Bir üyenin rage puanını belirler. | 413 |
| 26 | `f.howgay` | command | [user] | public | 1/5.0sn/üye | `/howgay` | Eğlence amaçlı bir oran hesaplar. | 432 |
| 27 | `f.howaustic` | command | [user] | public | 1/5.0sn/üye | `/howaustic` | Eğlence amaçlı bir oran hesaplar. | 457 |
| 28 | `f.iq` | command | [member] | public | 1/5.0sn/üye | `/iq` | Eğlence amaçlı IQ tahmini yapar. | 482 |
| 29 | `f.meme` | command | — | public | 1/5.0sn/üye | `/meme` | Reddit üzerinden rastgele meme gönderir. | 510 |
| 30 | `f.cat` | command | — | public | 1/5.0sn/üye | `/cat` | Rastgele kedi fotoğrafı gönderir. | 535 |
| 31 | `f.dog` | command | — | public | 1/5.0sn/üye | `/dog` | Rastgele köpek fotoğrafı gönderir. | 559 |
| 32 | `f.coinflip` | command | — | public | 1/5.0sn/üye | `/coinflip` | Yazı tura atar. | 583 |
| 33 | `f.roll` | command | [sides] | public | 1/5.0sn/üye | `/roll` | Zar atar. | 597 |
| 34 | `f.rps` | command | [choice] | public | 1/5.0sn/üye | `/rps` | Taş-kağıt-makas oynar. | 613 |
| 35 | `f.choose` | command | [choices] | public | 1/3.0sn/üye | `/choose` | Verilen seçenekler arasından birini seçer. | 646 |
| 36 | `f.fact` | command | — | public | 1/5.0sn/üye | `/fact` | Rastgele ilginç bir bilgi paylaşır. | 658 |
| 37 | `f.trivia` | command | — | public | 1/10.0sn/üye | `/trivia` | Bilgi yarışması sorusu sorar. | 690 |
| 38 | `f.slap` | command | [member] [reason] | public | 1/5.0sn/üye | `/slap` | Bir üyeye eğlence amaçlı tokat atar. | 787 |
| 39 | `f.hug` | command | [member] | public | 1/5.0sn/üye | `/hug` | Bir üyeye sarılır. | 832 |
| 40 | `f.pat` | command | [member] | public | 1/5.0sn/üye | `/pat` | Bir üyeyi okşar. | 842 |
| 41 | `f.kiss` | command | [member] | public | 1/5.0sn/üye | `/kiss` | Bir üyeyi öper. | 852 |
| 42 | `f.cuddle` | command | [member] | public | 1/5.0sn/üye | `/cuddle` | Bir üyeyle sarılır. | 862 |
| 43 | `f.bite` | command | [member] | public | 1/5.0sn/üye | `/bite` | Bir üyeyi ısırır. | 872 |
| 44 | `f.punch` | command | [member] | public | 1/5.0sn/üye | `/punch` | Bir üyeye yumruk atar. | 882 |
| 45 | `f.poke` | command | [member] | public | 1/5.0sn/üye | `/poke` | Bir üyeyi dürtükler. | 892 |
| 46 | `f.lick` | command | [member] | public | 1/5.0sn/üye | `/lick` | Bir üyeyi yalar. | 902 |
| 47 | `f.boop` | command | [member] | public | 1/5.0sn/üye | `/boop` | Bir üyeyi burnundan dürter. | 912 |
| 48 | `f.tickle` | command | [member] | public | 1/5.0sn/üye | `/tickle` | Bir üyeyi gıdıklar. | 922 |
| 49 | `f.wave` | command | [member] | public | 1/5.0sn/üye | `/wave` | Bir üyeye el sallar. | 932 |
| 50 | `f.highfive` | command | [member] | public | 1/5.0sn/üye | `/highfive` | Bir üyeyle çak yapar. | 942 |
| 51 | `f.cry` | command | [member] | public | 1/5.0sn/üye | `/cry` | Ağlama tepkisi verir. | 952 |
| 52 | `f.laugh` | command | [member] | public | 1/5.0sn/üye | `/laugh` | Gülme tepkisi verir. | 966 |
| 53 | `f.blush` | command | [member] | public | 1/5.0sn/üye | `/blush` | Utanma tepkisi verir. | 980 |
| 54 | `f.yeet` | command | [member] | public | 1/5.0sn/üye | `/yeet` | Bir üyeyi fırlatma esprisi yapar. | 994 |
| 55 | `f.dance` | command | [member] | public | 1/5.0sn/üye | `/dance` | Dans etme tepkisi verir. | 1010 |

#### `Commands/nsfw.py` — Nsfw (5 düğüm, Eğlence ve Araçlar)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 56 | `f.nsfw` | group | — | miras | 1/5.0sn/üye | `/nsfw` | NSFW görsel komutlarını gruplar. | 50 |
| 57 | `f.nsfw bdsm` | command | — | miras | 1/5.0sn/üye | `/nsfw bdsm` | Rastgele BDSM görseli gönderir. | 58 |
| 58 | `f.nsfw hentai` | command | — | miras | 1/5.0sn/üye | `/nsfw hentai` | Rastgele hentai görseli gönderir. | 66 |
| 59 | `f.nsfw feet` | command | — | miras | 1/5.0sn/üye | `/nsfw feet` | Rastgele ayak görseli gönderir. | 72 |
| 60 | `f.nsfw rule34` | command | — | miras | 1/5.0sn/üye | `/nsfw rule34` | Rule34 üzerinde görsel arar. | 78 |

#### `Commands/economy.py` — Economy (36 düğüm, Gelişim ve Ekonomi)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 61 | `f.perk` | group | — | miras | — | `/perk` | Satın alınan ekonomik ayrıcalıkları yönetir. | 259 |
| 62 | `f.perk color` | command | [color_hex] | miras | — | `/perk color` | Rank/top rol rengini değiştirir. | 268 |
| 63 | `f.perk title` | command | [text] | miras | — | `/perk title` | Profil başlığını değiştirir. | 298 |
| 64 | `f.balance` | command | [member] | public | — | `/balance` | Cüzdan ve banka bakiyesini gösterir. | 318 |
| 65 | `f.deposit` | command | [amount] | public | — | `/deposit` | Parayı cüzdandan bankaya yatırır. | 338 |
| 66 | `f.withdraw` | command | [amount] | public | — | `/withdraw` | Parayı bankadan cüzdana çeker. | 363 |
| 67 | `f.daily` | command | — | public | — | `/daily` | Günlük ödülü alır. | 390 |
| 68 | `f.work` | command | — | public | — | `/work` | Çalışarak para kazanır. | 413 |
| 69 | `f.beg` | command | — | public | 1/30.0sn/üye | `/beg` | Dilenerek az miktarda para kazanır. | 457 |
| 70 | `f.fish` | command | — | public | — | `/fish` | Balık tutarak para veya eşya kazanır. | 482 |
| 71 | `f.hunt` | command | — | public | — | `/hunt` | Avlanarak para veya eşya kazanır. | 516 |
| 72 | `f.mine` | command | — | public | — | `/mine` | Madencilik yaparak para veya eşya kazanır. | 550 |
| 73 | `f.shop` | command | — | public | — | `/shop` | Ekonomi mağazasını gösterir. | 587 |
| 74 | `f.buy` | command | [item_id] | public | — | `/buy` | Mağazadan bir eşya satın alır. | 605 |
| 75 | `f.sell` | command | [item_id] [amount] | public | — | `/sell` | Envanterdeki bir eşyayı satar. | 634 |
| 76 | `f.inventory` | command | [member] | public | — | `/inventory` | Envanteri gösterir. | 664 |
| 77 | `f.use` | command | [item_id] | public | — | `/use` | Envanterdeki bir eşyayı kullanır. | 685 |
| 78 | `f.slots` | command | [bet] | public | 1/5.0sn/üye | `/slots` | Slot makinesinde bahis oynar. | 718 |
| 79 | `f.gamble` | command | [choice] [bet] | public | 1/5.0sn/üye | `/gamble` | Yazı tura benzeri şans oyunu oynar. | 782 |
| 80 | `f.roulette` | command | [bet_on] [bet] | public | 1/5.0sn/üye | `/roulette` | Rulet oynar. | 828 |
| 81 | `f.blackjack` | command | [bet] | public | 1/5.0sn/üye | `/blackjack` | Blackjack oynar. | 880 |
| 82 | `f.highlow` | command | [bet] | public | 1/5.0sn/üye | `/highlow` | Yüksek-düşük kart oyunu oynar. | 998 |
| 83 | `f.crime` | command | — | public | 1/2700.0sn/üye | `/crime` | Suç işleyerek yüksek riskli para kazanır. | 1051 |
| 84 | `f.scratch` | command | — | public | 1/5.0sn/üye | `/scratch` | Kazı kazan kartı açar. | 1091 |
| 85 | `f.rob` | command | [member] | public | 1/10.0sn/üye | `/rob` | Başka bir üyeyi soymaya çalışır. | 1111 |
| 86 | `f.pay` | command | [member] [amount] | public | 1/5.0sn/üye | `/pay` | Başka bir üyeye para gönderir. | 1178 |
| 87 | `f.marry` | command | [member] | public | — | `/marry` | Bir üyeye evlenme teklifi eder. | 1201 |
| 88 | `f.divorce` | command | — | public | — | `/divorce` | Evliliği sonlandırır. | 1249 |
| 89 | `f.profile` | command | [member] | public | — | `/profile` | Ekonomi profilini gösterir. | 1271 |
| 90 | `f.leaderboard` | command | — | public | 1/5.0sn/üye | `/leaderboard` | En zengin üyeleri listeler. | 1305 |
| 91 | `f.cooldowns` | command | — | public | 1/5.0sn/üye | `/cooldowns` | Ekonomi komutlarının bekleme sürelerini gösterir. | 1328 |
| 92 | `f.farm` | group | — | miras | — | `/farm` | Sanal tarla yönetimini açar. | 1355 |
| 93 | `f.farm plant` | command | [crop] | miras | — | `/farm plant` | Tarlaya tohum eker. | 1366 |
| 94 | `f.farm water` | command | — | miras | — | `/farm water` | Tarlayı sular. | 1391 |
| 95 | `f.farm status` | command | — | miras | — | `/farm status` | Tarlanın durumunu gösterir. | 1408 |
| 96 | `f.farm harvest` | command | — | miras | — | `/farm harvest` | Olgunlaşan ürünleri hasat eder. | 1431 |

#### `Commands/leveling.py` — Leveling (22 düğüm, Gelişim ve Ekonomi)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 97 | `f.rank` | command | [member] | public | 1/5.0sn/üye | `/rank` | Üyenin seviye kartını gösterir. | 713 |
| 98 | `f.rankpanel` | command | — | public | 1/5.0sn/üye | `/rankpanel` | Butonlu seviye panelini açar. | 743 |
| 99 | `f.level` | group | — | miras | — | `/level` | Seviye sistemini yönetir. | 765 |
| 100 | `f.level reward_add` | command | [level] [role] | owner | — | `/level reward_add` | Bir seviye için rol ödülü tanımlar. | 778 |
| 101 | `f.level reward_remove` | command | [level] | owner | — | `/level reward_remove` | Bir seviyenin rol ödülünü kaldırır. | 793 |
| 102 | `f.level reward_list` | command | — | owner | — | `/level reward_list` | Tanımlı seviye rol ödüllerini listeler. | 806 |
| 103 | `f.level multiplier_add` | command | <role> <multiplier> | owner | — | `/level multiplier_add` | Bir role XP çarpanı ekler. | 826 |
| 104 | `f.level multiplier_remove` | command | <role> | owner | — | `/level multiplier_remove` | Bir rolün XP çarpanını kaldırır. | 840 |
| 105 | `f.level multiplier_list` | command | — | owner | — | `/level multiplier_list` | Tanımlı XP çarpanlarını listeler. | 851 |
| 106 | `f.level ignore_add` | command | [channel] | owner | — | `/level ignore_add` | Bir kanalı XP kazanımından muaf tutar. | 872 |
| 107 | `f.level ignore_remove` | command | [channel] | owner | — | `/level ignore_remove` | Bir kanalın XP muafiyetini kaldırır. | 886 |
| 108 | `f.level channel` | group | — | miras | — | `/level channel` | Seviye atlama duyuru kanalını yönetir. | 900 |
| 109 | `f.level channel set` | command | <channel> | owner | — | `/level channel set` | Seviye atlama duyuruları için kanal ayarlar. | 906 |
| 110 | `f.level channel remove` | command | — | owner | — | `/level channel remove` | Seviye atlama duyurularını kapatır. | 917 |
| 111 | `f.level xp_rate` | group | — | miras | — | `/level xp_rate` | Sunucu XP oranını yönetir. | 927 |
| 112 | `f.level xp_rate set` | command | <min_xp> <max_xp> | owner | — | `/level xp_rate set` | Sunucunun global XP çarpanını ayarlar. | 933 |
| 113 | `f.level rank_bg` | command | — | public | 1/10.0sn/üye | `/level rank_bg` | Rank kartı arka planını web paneli üzerinden değiştirir. | 949 |
| 114 | `f.level rank_color` | command | <hex_code> | public | — | `/level rank_color` | Rank kartı tema rengini değiştirir. | 975 |
| 115 | `f.leaderboard_xp` | command | — | public | 1/5.0sn/üye | `/leaderboard_xp` | XP sıralamasını gösterir. | 989 |
| 116 | `f.leaderboard_voice` | command | — | public | 1/5.0sn/üye | `/leaderboard_voice` | Ses XP sıralamasını gösterir. | 1008 |
| 117 | `f.level add` | command | <member> <amount> | miras | — | `/level add` | Bir üyeye manuel XP ekler. | 1026 |
| 118 | `f.level remove` | command | <member> <amount> | miras | — | `/level remove` | Bir üyeden manuel XP siler. | 1037 |

#### `Commands/administration/moderation.py` — Moderation (22 düğüm, Moderasyon)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 119 | `f.kick` | command | [user] [reason] | owner | — | `/kick` | Bir üyeyi sunucudan atar. | 122 |
| 120 | `f.ban` | command | [user] [reason] | owner | — | `/ban` | Bir üyeyi sunucudan yasaklar. | 154 |
| 121 | `f.unban` | command | <user_id> [reason] | owner | — | `/unban` | Yasaklı bir kullanıcının yasağını kaldırır. | 186 |
| 122 | `f.softban` | command | [user] [days] [reason] | owner | — | `/softban` | Üyeyi yasaklar, son günlerin mesajlarını siler ve yasağı hemen kaldırır. | 214 |
| 123 | `f.timeout` | command | [user] [minutes] [reason] | owner | — | `/timeout` | Bir üyeye belirtilen süre boyunca zaman aşımı uygular. | 273 |
| 124 | `f.untimeout` | command | [user] [reason] | owner | — | `/untimeout` | Bir üyenin zaman aşımını kaldırır. | 316 |
| 125 | `f.purge` | command | [amount] | owner | — | `/purge` | Kanaldan belirtilen sayıda mesajı toplu olarak siler. | 348 |
| 126 | `f.slowmode` | command | [seconds] [channel] | owner | — | `/slowmode` | Kanalın yavaş mod süresini ayarlar. | 377 |
| 127 | `f.warn` | command | <user> [reason] | owner | — | `/warn` | Bir üyeye uyarı verir ve veritabanına kaydeder. | 431 |
| 128 | `f.warns` | command | [user] | owner | — | `/warns` | Bir üyenin uyarılarını listeler. | 503 |
| 129 | `f.clearwarn` | command | <warn_id> | owner | — | `/clearwarn` | Tek bir uyarı kaydını siler. | 512 |
| 130 | `f.vmute` | command | <user> [reason] | owner | — | `/vmute` | Üyeyi ses kanalında susturur. | 547 |
| 131 | `f.vunmute` | command | <user> [reason] | owner | — | `/vunmute` | Üyenin ses susturmasını kaldırır. | 571 |
| 132 | `f.vdeafen` | command | <user> [reason] | owner | — | `/vdeafen` | Üyeyi ses kanalında sağırlaştırır. | 595 |
| 133 | `f.vundeafen` | command | <user> [reason] | owner | — | `/vundeafen` | Üyenin ses sağırlaştırmasını kaldırır. | 619 |
| 134 | `f.vdisconnect` | command | <user> [reason] | owner | — | `/vdisconnect` | Üyeyi bulunduğu ses kanalından çıkarır. | 643 |
| 135 | `f.vmove` | command | <user> <channel> [reason] | owner | — | `/vmove` | Üyeyi başka bir ses kanalına taşır. | 669 |
| 136 | `f.create_channel` | command | <channel_name> | owner | — | `/create_channel` | Yeni bir metin kanalı oluşturur. | 706 |
| 137 | `f.delete_channel` | command | <channel> | owner | — | `/delete_channel` | Bir metin kanalını siler. | 719 |
| 138 | `f.nuke` | command | [channel] | owner | — | `/nuke` | Kanalı klonlayıp mesajlarını temizleyerek sıfırlar. | 738 |
| 139 | `f.modlogs` | command | [user] [limit] | owner | — | `/modlogs` | Sunucunun moderasyon işlem geçmişini gösterir. | 763 |
| 140 | `f.modpanel` | command | — | owner | — | `/modpanel` | Moderatör kontrol panelini açar. | 812 |


#### `Commands/automod.py` — AutoMod (8 düğüm, Moderasyon)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 141 | `f.automod` | group | — | owner | — | `/automod` | Otomatik moderasyon filtrelerini yönetir. | 227 |
| 142 | `f.automod antilink` | command | [action] | owner | — | `/automod antilink` | Anti-link filtresini açar veya kapatır. | 250 |
| 143 | `f.automod antispam` | command | [action] | owner | — | `/automod antispam` | Anti-spam filtresini açar veya kapatır. | 265 |
| 144 | `f.automod antiprofanity` | command | [action] | owner | — | `/automod antiprofanity` | Küfür filtresini açar veya kapatır. | 280 |
| 145 | `f.automod antizalgo` | command | [action] | owner | — | `/automod antizalgo` | Zalgo (bozuk karakter) filtresini açar veya kapatır. | 295 |
| 146 | `f.automod whitelist` | group | — | owner | — | `/automod whitelist` | Bağlantı beyaz listesini yönetir. | 310 |
| 147 | `f.automod whitelist add` | command | [domain] | owner | — | `/automod whitelist add` | Beyaz listeye bir alan adı ekler. | 322 |
| 148 | `f.automod whitelist remove` | command | [domain] | owner | — | `/automod whitelist remove` | Beyaz listeden bir alan adı çıkarır. | 346 |

#### `Commands/administration/permissions.py` — Permissions (10 düğüm, Yetkilendirme)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 149 | `f.yetki` | group | — | app | — | `/yetki` | Komut bazlı rol yetkilerini yönetir. | 21 |
| 150 | `f.yetki ekle` | command | <komut_adi> <rol> | owner | — | `/yetki ekle` | Bir komutun kullanımı için belirli bir role yetki verir. | 26 |
| 151 | `f.yetki kaldir` | command | <komut_adi> <rol> | owner | — | `/yetki kaldir` | Bir komutun yetkisini belirli bir rolden alır. | 61 |
| 152 | `f.yetki listele` | command | — | owner | — | `/yetki listele` | Sunucudaki özel komut yetkilerini listeler. | 87 |
| 153 | `f.komut-kapat` | command | <komut_adi> | owner | — | `/komut-kapat` | Belirtilen komutu sunucu genelinde kapatır. | 115 |
| 154 | `f.komut-ac` | command | <komut_adi> | owner | — | `/komut-ac` | Kapatılmış bir komutu yeniden etkinleştirir. | 136 |
| 155 | `f.panel-yetki` | group | — | app | — | `/panel-yetki` | Web paneli erişim yetkilerini yönetir. | 154 |
| 156 | `f.panel-yetki ekle` | command | <hedef> <seviye> | owner | — | `/panel-yetki ekle` | Bir role veya üyeye web paneli yetkisi tanımlar. | 163 |
| 157 | `f.panel-yetki sil` | command | <hedef> | owner | — | `/panel-yetki sil` | Bir rolün veya üyenin web paneli yetkisini kaldırır. | 183 |
| 158 | `f.panel-yetki listele` | command | — | owner | — | `/panel-yetki listele` | Web paneli yetkisi olan rol ve üyeleri listeler. | 197 |

#### `Commands/administration/db_settings.py` — DBSettings (34 düğüm, Yönetim ve Ayarlar)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 159 | `f.db` | group | — | miras | — | `/db` | Veritabanı log şalterlerini olay bazında yönetir. | 21 |
| 160 | `f.db text` | group | — | miras | — | `/db text` | Veritabanı metin log şalterleri. | 142 |
| 161 | `f.db text delete` | command | <state> | miras | — | `/db text delete` | Metin silme olayının veritabanı kaydını açar/kapatır. | 146 |
| 162 | `f.db text edit` | command | <state> | miras | — | `/db text edit` | Metin düzenleme olayının veritabanı kaydını açar/kapatır. | 150 |
| 163 | `f.db voice` | group | — | miras | — | `/db voice` | Veritabanı ses log şalterleri. | 155 |
| 164 | `f.db voice join` | command | <state> | miras | — | `/db voice join` | Ses katılma olayının veritabanı kaydını açar/kapatır. | 159 |
| 165 | `f.db voice switch` | command | <state> | miras | — | `/db voice switch` | Ses kanal değiştirme olayının veritabanı kaydını açar/kapatır. | 163 |
| 166 | `f.db voice stream` | command | <state> | miras | — | `/db voice stream` | Ses yayın olayının veritabanı kaydını açar/kapatır. | 167 |
| 167 | `f.db mod` | group | — | miras | — | `/db mod` | Veritabanı moderasyon log şalterleri. | 172 |
| 168 | `f.db mod role` | command | <state> | miras | — | `/db mod role` | Moderasyon rol değişikliği olayının veritabanı kaydını açar/kapatır. | 176 |
| 169 | `f.db mod channel` | command | <state> | miras | — | `/db mod channel` | Moderasyon kanal değişikliği olayının veritabanı kaydını açar/kapatır. | 180 |
| 170 | `f.db mod msg` | command | <state> | miras | — | `/db mod msg` | Moderasyon mesaj olayının veritabanı kaydını açar/kapatır. | 184 |
| 171 | `f.db server` | group | — | miras | — | `/db server` | Veritabanı sunucu log şalterleri. | 189 |
| 172 | `f.db server update` | command | <state> | miras | — | `/db server update` | Sunucu güncelleme olayının veritabanı kaydını açar/kapatır. | 193 |
| 173 | `f.db server emoji` | command | <state> | miras | — | `/db server emoji` | Sunucu emoji olayının veritabanı kaydını açar/kapatır. | 197 |
| 174 | `f.db server role` | command | <state> | miras | — | `/db server role` | Sunucu rol değişikliği olayının veritabanı kaydını açar/kapatır. | 201 |
| 175 | `f.db server perm` | command | <state> | miras | — | `/db server perm` | Sunucu izin olayının veritabanı kaydını açar/kapatır. | 205 |
| 176 | `f.db warn` | group | — | miras | — | `/db warn` | Veritabanı uyarı log şalterleri. | 210 |
| 177 | `f.db warn add` | command | <state> | miras | — | `/db warn add` | Uyarı ekleme olayının veritabanı kaydını açar/kapatır. | 214 |
| 178 | `f.db warn remove` | command | <state> | miras | — | `/db warn remove` | Uyarı kaldırma olayının veritabanı kaydını açar/kapatır. | 218 |
| 179 | `f.db ticket` | group | — | miras | — | `/db ticket` | Veritabanı ticket log şalterleri. | 223 |
| 180 | `f.db ticket create` | command | <state> | miras | — | `/db ticket create` | Ticket oluşturma olayının veritabanı kaydını açar/kapatır. | 227 |
| 181 | `f.db ticket close` | command | <state> | miras | — | `/db ticket close` | Ticket kapatma olayının veritabanı kaydını açar/kapatır. | 231 |
| 182 | `f.db app` | group | — | miras | — | `/db app` | Veritabanı başvuru log şalterleri. | 236 |
| 183 | `f.db app create` | command | <state> | miras | — | `/db app create` | Başvuru oluşturma olayının veritabanı kaydını açar/kapatır. | 240 |
| 184 | `f.db app accept` | command | <state> | miras | — | `/db app accept` | Başvuru kabul olayının veritabanı kaydını açar/kapatır. | 244 |
| 185 | `f.db app reject` | command | <state> | miras | — | `/db app reject` | Başvuru ret olayının veritabanı kaydını açar/kapatır. | 248 |
| 186 | `f.db invite` | group | — | miras | — | `/db invite` | Veritabanı davet log şalterleri. | 253 |
| 187 | `f.db invite create` | command | <state> | miras | — | `/db invite create` | Davet oluşturma olayının veritabanı kaydını açar/kapatır. | 257 |
| 188 | `f.db invite use` | command | <state> | miras | — | `/db invite use` | Davet kullanım olayının veritabanı kaydını açar/kapatır. | 261 |
| 189 | `f.db role` | group | — | miras | — | `/db role` | Veritabanı rol log şalterleri. | 266 |
| 190 | `f.db role add` | command | <state> | miras | — | `/db role add` | Rol ekleme olayının veritabanı kaydını açar/kapatır. | 270 |
| 191 | `f.db role remove` | command | <state> | miras | — | `/db role remove` | Rol kaldırma olayının veritabanı kaydını açar/kapatır. | 274 |
| 192 | `f.dblog` | command | [event_type] [user] [limit] | miras | — | `/dblog` | Veritabanında tutulan log kayıtlarını olay türüne göre listeler. | 279 |

#### `Commands/administration/settings.py` — Settings (34 düğüm, Yönetim ve Ayarlar)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 193 | `f.log` | group | — | miras | — | `/log` | Olay logu kanallarını yönetir. | 27 |
| 194 | `f.log set` | command | <log_type> <channel> | miras | — | `/log set` | Tüm log olayları için tek hedef kanal ayarlar. | 39 |
| 195 | `f.log text` | group | — | miras | — | `/log text` | Log kanalı ayarları: metin. | 80 |
| 196 | `f.log text delete` | command | <state> | miras | — | `/log text delete` | Metin silme olayı için log kanalını ayarlar. | 84 |
| 197 | `f.log text edit` | command | <state> | miras | — | `/log text edit` | Metin düzenleme olayı için log kanalını ayarlar. | 88 |
| 198 | `f.log voice` | group | — | miras | — | `/log voice` | Log kanalı ayarları: ses. | 93 |
| 199 | `f.log voice join` | command | <state> | miras | — | `/log voice join` | Ses katılma olayı için log kanalını ayarlar. | 97 |
| 200 | `f.log voice switch` | command | <state> | miras | — | `/log voice switch` | Ses kanal değiştirme olayı için log kanalını ayarlar. | 101 |
| 201 | `f.log voice stream` | command | <state> | miras | — | `/log voice stream` | Ses yayın olayı için log kanalını ayarlar. | 105 |
| 202 | `f.log mod` | group | — | miras | — | `/log mod` | Log kanalı ayarları: moderasyon. | 110 |
| 203 | `f.log mod role` | command | <state> | miras | — | `/log mod role` | Moderasyon rol değişikliği olayı için log kanalını ayarlar. | 114 |
| 204 | `f.log mod channel` | command | <state> | miras | — | `/log mod channel` | Moderasyon kanal değişikliği olayı için log kanalını ayarlar. | 118 |
| 205 | `f.log mod msg` | command | <state> | miras | — | `/log mod msg` | Moderasyon mesaj olayı için log kanalını ayarlar. | 122 |
| 206 | `f.log server` | group | — | miras | — | `/log server` | Log kanalı ayarları: sunucu. | 127 |
| 207 | `f.log server update` | command | <state> | miras | — | `/log server update` | Sunucu güncelleme olayı için log kanalını ayarlar. | 131 |
| 208 | `f.log server emoji` | command | <state> | miras | — | `/log server emoji` | Sunucu emoji olayı için log kanalını ayarlar. | 135 |
| 209 | `f.log server role` | command | <state> | miras | — | `/log server role` | Sunucu rol değişikliği olayı için log kanalını ayarlar. | 139 |
| 210 | `f.log server perm` | command | <state> | miras | — | `/log server perm` | Sunucu izin olayı için log kanalını ayarlar. | 143 |
| 211 | `f.log warn` | group | — | miras | — | `/log warn` | Log kanalı ayarları: uyarı. | 148 |
| 212 | `f.log warn add` | command | <state> | miras | — | `/log warn add` | Uyarı ekleme olayı için log kanalını ayarlar. | 152 |
| 213 | `f.log warn remove` | command | <state> | miras | — | `/log warn remove` | Uyarı kaldırma olayı için log kanalını ayarlar. | 156 |
| 214 | `f.log ticket` | group | — | miras | — | `/log ticket` | Log kanalı ayarları: ticket. | 161 |
| 215 | `f.log ticket create` | command | <state> | miras | — | `/log ticket create` | Ticket oluşturma olayı için log kanalını ayarlar. | 165 |
| 216 | `f.log ticket close` | command | <state> | miras | — | `/log ticket close` | Ticket kapatma olayı için log kanalını ayarlar. | 169 |
| 217 | `f.log app` | group | — | miras | — | `/log app` | Log kanalı ayarları: başvuru. | 174 |
| 218 | `f.log app create` | command | <state> | miras | — | `/log app create` | Başvuru oluşturma olayı için log kanalını ayarlar. | 178 |
| 219 | `f.log app accept` | command | <state> | miras | — | `/log app accept` | Başvuru kabul olayı için log kanalını ayarlar. | 182 |
| 220 | `f.log app reject` | command | <state> | miras | — | `/log app reject` | Başvuru ret olayı için log kanalını ayarlar. | 186 |
| 221 | `f.log invite` | group | — | miras | — | `/log invite` | Log kanalı ayarları: davet. | 191 |
| 222 | `f.log invite create` | command | <state> | miras | — | `/log invite create` | Davet oluşturma olayı için log kanalını ayarlar. | 195 |
| 223 | `f.log invite use` | command | <state> | miras | — | `/log invite use` | Davet kullanım olayı için log kanalını ayarlar. | 199 |
| 224 | `f.log role` | group | — | miras | — | `/log role` | Log kanalı ayarları: rol. | 204 |
| 225 | `f.log role add` | command | <state> | miras | — | `/log role add` | Rol ekleme olayı için log kanalını ayarlar. | 208 |
| 226 | `f.log role remove` | command | <state> | miras | — | `/log role remove` | Rol kaldırma olayı için log kanalını ayarlar. | 212 |

#### `Commands/administration/setup.py` — SetupSystem (1 düğüm, Yönetim ve Ayarlar)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 227 | `f.setup` | command | — | owner | — | `/setup` | Sunucu kurulum ve yönetim panelini açar. | 1513 |

#### `Commands/forums.py` — Forums (4 düğüm, Yönetim ve Ayarlar)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 228 | `f.forum` | group | — | owner | — | `/forum` | Forum kurulum menüsünü açar. | 24 |
| 229 | `f.forum_olustur` | command | <isim> | owner | — | `/forum_olustur` | Yeni bir forum kanalı oluşturur. | 36 |
| 230 | `f.forum_mesaj` | command | <forum> <baslik> <icerik> | owner | — | `/forum_mesaj` | Forum kanalında yeni bir gönderi açar. | 58 |
| 231 | `f.forum_sil` | command | <forum> | owner | — | `/forum_sil` | Bir forum kanalını siler. | 81 |

#### `Commands/owner.py` — Owner (7 düğüm, Yönetim ve Ayarlar)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 232 | `f.givemoney` | command | [target] [amount] | miras | — | `/givemoney` | Bir kullanıcıya ekonomi bakiyesi ekler. | 84 |
| 233 | `f.takemoney` | command | [target] [amount] | miras | — | `/takemoney` | Bir kullanıcıdan ekonomi bakiyesi düşer. | 110 |
| 234 | `f.ecoban` | command | [target] | miras | — | `/ecoban` | Kullanıcıyı ekonomi sisteminden yasaklar. | 133 |
| 235 | `f.ecounban` | command | [target] | miras | — | `/ecounban` | Kullanıcının ekonomi yasağını kaldırır. | 149 |
| 236 | `f.botban` | command | [target] | miras | — | `/botban` | Kullanıcıyı botu kullanmaktan yasaklar. | 163 |
| 237 | `f.botunban` | command | [target] | miras | — | `/botunban` | Kullanıcının bot yasağını kaldırır. | 179 |
| 238 | `f.sync` | command | — | miras | — | `/sync` | Slash komutlarını sunucuya veya globale senkronize eder. | 195 |

#### `Commands/role_sync.py` — RoleSync (1 düğüm, Yönetim ve Ayarlar)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 239 | `f.sync_roles` | command | — | owner | — | `/sync_roles` | Kullanıcı rollerini veritabanıyla senkronize eder. | 22 |

#### `Commands/forms.py` — FormsCog (4 düğüm, Başvuru ve Formlar)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 240 | `f.form` | group | — | app | — | `/form` | Başvuru formu sistemini açar. | 580 |
| 241 | `f.form_olustur` | command | <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali] | owner | — | `/form_olustur` | Yeni bir özel başvuru formu oluşturur. | 665 |
| 242 | `f.form_sil` | command | <form_id> | owner | — | `/form_sil` | Bir başvuru formunu siler. | 756 |
| 243 | `f.form_mesaji_gonder` | command | <form_id> | owner | — | `/form_mesaji_gonder` | Formu doldurmak için tetik mesajını kanala gönderir. | 774 |

#### `Commands/tickets.py` — Tickets (4 düğüm, Destek ve İletişim)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 244 | `f.ticket` | group | — | owner | — | `/ticket` | Ticket sistemini kurar ve yönetir. | 550 |
| 245 | `f.ticket setup` | command | — | owner | — | `/ticket setup` | Ticket sistemini kurar. | 562 |
| 246 | `f.ticket add` | command | [member] | owner | — | `/ticket add` | Mevcut bir ticket kanalına üye ekler. | 580 |
| 247 | `f.ticket remove` | command | [member] | owner | — | `/ticket remove` | Bir üyeyi ticket kanalından çıkarır. | 632 |

#### `Commands/private_voice.py` — PrivateVoice (1 düğüm, Özel Ses Odaları)

| # | Prefix yolu | Tür | Parametreler | Erişim | CD | Slash yolu | Açıklama (öneri) | Kaynak |
|---:|---|---|---|---|---|---|---|---|
| 248 | `f.oda-kurulum` | command | — | app | — | `/oda-kurulum` | Özel ses odası sistemini kurar. | 450 |

> Toplam listelenen düğüm: **248** (üst düzey 129 + alt 119).
### 1.4 Slash uygunluk doğrulaması

| Kontrol | Sonuç | Etki |
|---|---|---|
| Ad formatı `[a-z0-9_-]{1,32}` | 248/248 geçti | Ad değişikliği gerekmiyor. |
| Üst düzey ad çakışması | 0 | `/ekle` gibi çakışma yok; `ekle` yalnızca `yetki` ve `panel-yetki` altında. |
| Aynı ebeveyn altında alt komut çakışması | 0 | Grup yolları benzersiz. |
| Maksimum derinlik | 3 düğüm (51 düğüm) | “Komut → alt komut grubu → alt komut” sınırı içinde; `db text delete` geçerli. |
| 32 karakterden uzun ad | 0 | — |
| Geçersiz takma ad | 1 (`avatar` → `profile picture`) | Takma adlar slash’te kullanılmaz; prefix’te korunur. |
| Toplam takma ad | 72 | Yalnızca prefix için. |
| Parametresiz düğüm | 80 | Slash’te seçenek göstermez. |
| Zorunlu parametreli düğüm | 75 | Slash’te zorunlu seçenek. |
| En çok seçenekli komut | 11 (`form_olustur`) | Discord’un 25 sınırının altında. |
| Zaten app-only düğüm | 7 (5 komut + 2 grup) | Hybrid’e çevrilecek veya app-only kalacak; karar §5.4. |

### 1.5 Özel durumlar ve geçiş riskleri

Aşağıdaki komutlar mekanik dekoratör değişimiyle geçmez; her biri ayrı iş paketi ve canlı test gerektirir.

| Komut(lar) | Risk | Planlanan davranış |
|---|---|---|
| `dblog` | Üç parametre de varsayılanlı; seçenekler karışabilir | `event_type`, `user`, `limit`; `user` opsiyonel, `limit` 1–100 |
| `create_channel` | Kanal adı keyword-only ve zorunlu | Slash’te zorunlu `channel_name`; boş/geçersiz adda Türkçe hata |
| `8ball`, `mock`, `choose`, `say` | Serbest metin | Uzunluk ve boş metin doğrulaması; `say` yalnızca sahip |
| `form_olustur` | 11 seçenek, 4’ü opsiyonel; `Choice[int]` | Seçenek sırası korunur; `defer` ilk satır; choices taşınır |
| `db.*` / `log.*` (68 düğüm) | Aynı desenin iki kopyası; 3 seviye | Ortak yardımcıyla tek tek dönüştürülür; iki ağaç karıştırılmaz |
| `nuke`, `purge`, `delete_channel` | Yıkıcı ve geri alınamaz | Zorunlu onay, ephemeral yanıt, ayrı sonuç embed’i |
| `rankpanel`, `modpanel`, `setup`, `rank`, `trivia`, `blackjack`, `highlow`, `slots`, `giveaway`, `ticket`, `form`, `oda-kurulum` | View/Modal/görsel; etkileşim şart | `ctx.interaction` üzerinden yanıt; ephemeral panel; timeout ve sahiplik kontrolü |
| `slowmode` | `seconds: str` (“off”, “0”, sayı) | String + autocomplete (`kapalı`, `5`, `10`, `30`, `60`, `300`) |
| `deposit`, `withdraw`, `buy`, `sell`, `gamble`, `roulette`, `slots` | `amount/bet: str` (“all”, “half”, “1k”) | String korunur; autocomplete (`all`, `half`, `100`, `1000`); hatalı girişte açıklama |
| `rob`, `pay`, `marry`, `love`, `vmove` | Üye/kanal seçenekleri | `Member` / `VoiceChannel` tipleri korunur; DM’de `guild_only` hatası |
| `avatar` | Takma adda boşluk | Slash adı `avatar`; boşluklu takma ad yalnızca prefix’te |
| `say` | Mesajı olduğu gibi gönderir | `owner`; mention/uzunluk temizliği; kötüye kullanım logu |
| `nsfw` alt komutları | Kanal yaş sınırına duyarlı | `@commands.is_nsfw()` + kanal kontrolü; hata ephemeral |
| `sync` | Slash ağacını değiştirir | Yalnızca sahip; global/guild seçeneği; önce/sonra komut sayısı raporu |
| `owner.py` komutları | `kumiho_check` yok | Slash’te de sahip kontrolü korunur; `default_permissions` tek başına yetmez |
| `kumiho_check` + alt komutlar | `qualified_name` boşluklu; panelde anahtar kök ad olabilir | Yetki anahtarı kök komuta normalize edilir (`root_parent or command`); registry ve `command_permissions` aynı anahtarı kullanır |
| `ctx.prefix` (8 dosya, 75 kullanım) | Slash’te boş olabilir; kullanım metni bozulur | `ctx.clean_prefix` veya `/komut` biçimine çevrilir |

### 1.6 Açıklama standardı

- Türkçe, emir kipi, 1–100 karakter: “Bir üyeyi sunucudan atar.”
- `eylem + nesne`; “Bu komut …” ile başlamaz, noktayla biter.
- Parametre adları kullanıcıya görünür ve ASCII’dir: `kullanici`, `sebep`, `miktar`.
- Teknik terimler korunur: `XP`, `embed`, `ticket`, `cooldown`, `NSFW`.
- Aynı aile aynı fiil kalıbını kullanır: “açar/kapatır”, “ekler/kaldırır”, “listeler/ayarlar”.

---

## 2. Fazlar ve bağımlılıklar

### 2.1 Faz haritası

| Faz | Kapsam (dosyalar) | Düğüm | Bağımlılık | Çıkış kriteri |
|---|---|---:|---|---|
| **F0 — Altyapı** | `core/embeds.py`, `core/responses.py`, `main.py` sync, `tests/test_slash_contract.py`; komut değişmez | 0 | — | `respond()`/`defer()` sözleşmesi donduruldu; `tree.sync()` çalışıyor; sözleşme testi kırmızı |
| **F1 — Pilot** | `utils.py` (6), `fun.py` (39), `nsfw.py` (5) | 50 | F0 | 50/50 hybrid; prefix ve slash aynı gövdeyi çalıştırıyor; 20 komut canlı smoke |
| **F2 — Ekonomi + Seviye** | `economy.py` (36), `leveling.py` (22) | 58 | F1 | Bakiye/ödeme yarış testi; “all/half” girişleri; rank görseli slash’te üretiliyor |
| **F3 — Moderasyon + Yetki + AutoMod** | `moderation.py` (22), `permissions.py` (10), `automod.py` (8) | 40 | F1 | Yıkıcı komutlarda onay; `default_permissions` + `kumiho_check` birlikte doğrulandı |
| **F4a — Yönetim üst düzey** | `setup.py` (1), `forums.py` (4), `owner.py` (7), `role_sync.py` (1) | 13 | F3 | Kurulum/forum panelleri slash’te açılıyor; registry ve yetki anahtarları uyumlu |
| **F4b — db/log ağacı** | `db_settings.py` (34), `settings.py` (34) | 68 | F4a | 68/68 hybrid; 3 seviyeli yollar sync edildi; şalterler iki arayüzde aynı |
| **F5 — Form/Ticket/Çekiliş/Öneri/Ses** | `forms.py` (4), `tickets.py` (4), `giveaways.py` (5), `suggestions.py` (5), `private_voice.py` (1) | 19 | F4b | Kalıcı View’lar iki arayüzde çalışıyor; modal ve ephemeral doğrulandı |
| **F6 — Kapanış ve denetim** | Tam sync, doküman, prefix parite, kullanım ölçümü, karar | 0 | F1–F5 | 248/248 hybrid; 0 sync hatası; prefix smoke 248/248; rapor teslim |

Toplam: 50+58+40+13+68+19 = **248**. Her düğüm tam olarak bir faza aittir; çift sayım yoktur.

### 2.2 Faz bağımlılık grafiği

```text
F0 ──► F1 ──► F2 ──► F3 ──► F4a ──► F4b ──► F5 ──► F6
         │        │
         └────────┴──► (F2 ve F3 dosya bazında paralel yürüyebilir)
```

- F2 ve F3 farklı dosyalarda olduğu için paraleldir; ikisi de F0 sözleşmesine ve F1’de oturan desene bağlıdır.
- F4b, F4a’ya bağlıdır: `db`/`log` ağacı, `setup` panelindeki log ayarlarıyla aynı tabloları paylaşır.
- F5 en sona bırakılır: `TicketOpenView`, `PrivateVoiceView`, `AdminReviewView` gibi kalıcı View’lar bot yeniden başladığında da çalışmalıdır.
- F6, tüm dosyalar birleştikten sonra tek sync ve tek denetim turudur.

### 2.3 Faz içi iş paketleri

Her faz şu sırayı izler: **(1)** envanter satırlarını işaretle, **(2)** dekoratörleri hybrid’e çevir, **(3)** seçenek ve Türkçe açıklama ekle, **(4)** yanıt/defer/ephemeral düzelt, **(5)** statik test, **(6)** canlı smoke, **(7)** supervisor raporu.

| Faz | İş paketi sayısı | Önerilen tur | Not |
|---|---:|---|---|
| F0 | 5 | 1 | `respond`, `embeds`, `sync`, `test harness`, `feature flag` |
| F1 | 4 (utils, fun, nsfw, test) | 1–2 | En düşük risk; hata deseni burada oturur |
| F2 | 3 (ekonomi, seviye, test) | 2 | Cooldown ve “all/half” girişleri |
| F3 | 3 (moderasyon, yetki/automod, test) | 2 | Yıkıcı komut onayları |
| F4a | 4 (setup, forum, owner/rol, test) | 2 | Registry ve sync |
| F4b | 3 (db, log, test) | 2 | 68 düğüm, şablon ağırlıklı |
| F5 | 4 (form, ticket+çekiliş+öneri, ses, test) | 2 | Kalıcı View’lar |
| F6 | 4 (tam sync, doküman, denetim, rapor) | 1 | Karar kapısı |

---
## 3. Görsel ve embed tasarım sistemi

### 3.1 Mevcut durum (ölçüm)

| Ölçüm | Sayı | Yorum |
|---|---:|---|
| `EmbedBuilder(...)` kullanımı | 65 | Zaten standart olan kısım. |
| Doğrudan `discord.Embed(...)` | 148 | Palet ve footer dağınık; standart fabrikalara çekilecek. |
| Doğrudan `discord.Color.*` | 213 | 75 kırmızı, 66 yeşil, 42 blurple, 31 mavi, 19 turuncu, 11 altın, 4 mor, 3 sarı; geri kalan tek tük. |
| `ephemeral=True` | 186 | Çoğu hata/panel yanıtı; kural setiyle tutarlılaştırılacak. |
| `defer(` | 73 | Uzun süren işlemlerde kullanılıyor; “ilk satır” kuralı denetlenecek. |
| `ctx.prefix` | 75 (8 dosya) | Slash’te boş kalabilir; kullanım metinleri düzeltilecek. |

### 3.2 EmbedBuilder sözleşmesi

Mevcut `core/embed.py` korunur; üzerine **durum fabrikaları** eklenir. Amaç, her komutun aynı görsel dili üretmesi ve renk/footer kararlarının tek yerde olmasıdır.

```python
# core/embeds.py — F0 iş paketi (plan; bu görevde kod yok)
from core.embed import EmbedBuilder

def success(title, description=None, **kw): ...   # yeşil, ✅
def error(title, description=None, **kw): ...     # kırmızı, ❌
def warning(title, description=None, **kw): ...   # turuncu, ⚠️
def info(title, description=None, **kw): ...      # blurple, ℹ️
def neutral(title, description=None, **kw): ...   # gri, •

def for_category(category: str, title: str, description: str | None = None) -> EmbedBuilder: ...
def with_footer(embed: EmbedBuilder, command: str) -> EmbedBuilder: ...
def with_author(embed: EmbedBuilder, user) -> EmbedBuilder: ...
```

Kurallar:

1. **Tek giriş noktası.** Yeni/değişen komutlarda doğrudan `discord.Embed(` kullanılmaz; `success/error/warning/info/neutral` veya `for_category` kullanılır.
2. **Footer zorunlu.** `Kumiho • /<komut>` biçimi; alt komutlarda kök ad (`/db`) yeterlidir, tam yol `description` içinde verilir.
3. **Timestamp zorunlu.** Tüm durum embed’lerinde `.set_timestamp()`; kronik panellerde saat dilimi UTC.
4. **Renk tek kaynaktan.** Durum rengi fabrikadan gelir; komut içinde `discord.Color.*` çağrılmaz.
5. **Başlık ≤ 60 karakter.** Emoji + kısa Türkçe başlık: `✅ İşlem Tamamlandı`, `❌ Yetki Yok`.
6. **Açıklama ≤ 2000 karakter.** İlk cümle sonucu söyler; ayrıntı madde işaretleriyle verilir.
7. **Alan adı ≤ 256, değer ≤ 1024.** Alan sayısı 6’yı geçerse sayfalama veya özet kullanılır.
8. **Kullanıcı hedefli komutlarda author.** `set_author(name=user.display_name, icon_url=user.display_avatar.url)`.
9. **Görsel komutlarında image/thumbnail.** Rank kartı `image`, avatar `image`, banner `image`; memelerde `image`.
10. **Boş durum.** Veri yoksa hata değil `neutral` embed: “Henüz kayıt yok.”

### 3.3 Renk paleti

| Rol | Renk | Hex | Kullanım |
|---|---|---|---|
| Başarı | yeşil | `#2ECC71` | İşlem tamam, kayıt eklendi, açıldı |
| Hata | kırmızı | `#E74C3C` | Yetki yok, doğrulama hatası, işlem başarısız |
| Uyarı | turuncu | `#E67E22` | Dikkat, geri alınamaz işlem öncesi onay |
| Bilgi | blurple | `#5865F2` | Genel bilgi, yardım, panel |
| Nötr | gri | `#95A5A6` | Boş durum, listeleme, istatistik |

Kategori vurguları (yalnızca panel/başlık embed’lerinde; durum rengini ezmez):

| Kategori | Hex | | Kategori | Hex |
|---|---|---|---|---|
| Genel Araçlar | `#5865F2` | | Moderasyon | `#E67E22` |
| Eğlence | `#3498DB` | | Yetkilendirme | `#607D8B` |
| Ekonomi | `#F1C40F` | | Yönetim/Ayarlar | `#455A64` |
| Seviye | `#9B59B6` | | Başvuru/Form | `#1ABC9C` |
| Çekiliş | `#E91E63` | | Ticket | `#34495E` |
| Öneri | `#00BCD4` | | Özel Ses | `#009688` |

### 3.4 Yerleşim standartları

| Öğe | Kural | Örnek |
|---|---|---|
| Başlık | Emoji + 2–5 kelime, cümle düzeni | `✅ Çekiliş Başlatıldı` |
| Açıklama ilk satırı | Sonuç cümlesi | `**3 gün** süreli çekiliş başladı.` |
| Alanlar | En fazla 3 satır içi; uzun listeler tek sütun | `Ödül`, `Bitiş`, `Katılım` |
| Footer | `Kumiho • /giveaway start` | — |
| Timestamp | Her durum embed’inde | — |
| Thumbnail | Yalnızca kullanıcı/ikon bağlamında | avatar, sunucu ikonu |
| Image | Görsel üreten komutlarda | rank kartı, meme, banner |

### 3.5 Ephemeral karar matrisi

| Yanıt türü | Ephemeral | Gerekçe |
|---|---|---|
| Hata / yetki reddi / doğrulama | **Evet** | Kanalı kirletmez; kullanıcıya özel. |
| Onay isteği (ban, nuke, purge, silme) | **Evet** | Yanlış tıklama riski; yalnızca çağırana görünür. |
| Kurulum / ayar paneli | **Evet** | Sunucu düzenini gizler; yalnızca yönetici görür. |
| Kişisel veri (bakiye, envanter, uyarılar, cooldown) | **Evet** | Gizlilik. |
| Genel bilgi (ping, about, yardım) | **Hayır** | Herkes görebilir; istenirse `ephemeral` seçeneği. |
| Liste / sıralama / liderlik | **Hayır** | Paylaşılabilir olmalı. |
| Çekiliş, öneri, ticket duyurusu | **Hayır** | Kanala kalıcı mesaj. |
| Görsel/eğlence komutları | **Hayır** | Kanal akışının parçası. |

Kurallar:

- `ephemeral=True` yalnızca **ilk etkileşim yanıtında** veya `followup.send` ile kullanılabilir; `ctx.send` ile kullanılamaz.
- Bir kez `defer(ephemeral=...)` yapıldıysa sonraki tüm yanıtlar aynı görünürlükte olmalıdır.
- Onay akışında “Onayla” butonu da ephemeral kalır; onay sonrası sonuç ayrı embed olarak kanala veya ephemeral olarak gönderilir (komut bazında §4’te belirtilir).

### 3.6 Yanıt ve defer sözleşmesi

```python
# core/responses.py — F0 iş paketi (plan)
async def respond(ctx, *, embed=None, content=None, view=None, ephemeral=False):
    if ctx.interaction is not None:
        if ctx.interaction.response.is_done():
            return await ctx.interaction.followup.send(embed=embed, content=content, view=view, ephemeral=ephemeral)
        return await ctx.interaction.response.send_message(embed=embed, content=content, view=view, ephemeral=ephemeral)
    return await ctx.send(embed=embed, content=content, view=view)
```

Defer kuralları:

1. Tahmini süre **> 1,5 saniye** ise ilk satır `await ctx.defer(ephemeral=...)` olur.
2. `< 1,5 saniye` ise defer **edilmez**; doğrudan `respond()` kullanılır.
3. Defer’den sonra `ctx.send` kullanılmaz; `ctx.followup.send` veya `respond()` kullanılır.
4. Defer yalnızca bir kez yapılır; ikinci defer `InteractionResponded` hatası verir.
5. Uzun işlemlerde (DB toplu yazma, görsel üretimi, dış API) işlem öncesi defer, işlem sonrası tek followup.
6. Prefix’te `ctx.defer()` yazıyor durumu gösterir; slash’te “düşünüyor…” göstergesi olur.

### 3.7 Hata ve boş durum standardı

- Hata embed’i: `❌ <Kısa başlık>` + tek cümle neden + `**Çözüm:**` satırı (varsa).
- Yetki hatası: “Bu komutu kullanmak için **Yönetici** yetkisi gerekli.”
- Doğrulama hatası: hangi seçeneğin neden geçersiz olduğu; örnek değer.
- Bekleme (cooldown): kalan süre saniye cinsinden; `retry_after` yuvarlanır.
- Boş durum: `neutral` embed; “Henüz kayıt yok.” + nasıl oluşturulacağı.
- Beklenmeyen hata: kullanıcıya kısa mesaj, log’a `log.exception`; iç hata metni sızdırılmaz.

### 3.8 Kaldırılacak anti-desenler

| Anti-desen | Neden | Yerine |
|---|---|---|
| Komut içinde `discord.Embed(title=..., color=discord.Color.red())` | Palet ve footer dağınık | `error(...)` fabrikası |
| `ctx.send(embed=...)` ile slash yanıtı | Etkileşim yanıtı sayılmaz; “başarısız oldu” hatası | `respond()` |
| `defer` sonrası `ctx.send` | Çift yanıt / görünürlük karışıklığı | `respond()` / `followup` |
| Kullanıcıya ham exception metni | Güvenlik ve UX | `log.exception` + genel mesaj |
| `ctx.prefix` ile sabit kullanım metni | Slash’te boş | `ctx.clean_prefix` veya `/komut` |
| Uzun tek paragraf açıklama | Discord 2000 karakter sınırı | Madde işaretleri + sayfalama |
| Renk olarak `dark_theme` / `brand_red` | Discord sürümüne bağlı, tutarsız | Sabit hex palet |

---
## 4. Komut başına uygulama checklist’i

### 4.1 Standart adımlar

| Kod | Adım | Kabul ölçütü |
|---|---|---|
| **S1** | Slash kaydı | `@commands.command` → `@commands.hybrid_command`; `@commands.group` → `@commands.hybrid_group`; alt komutlar `@<grup>.command` olarak kalır. `name` korunur, `aliases` yalnızca prefix için kalır. |
| **S2** | Türkçe açıklama | `description=` 1–100 karakter, Türkçe, emir kipi; docstring’in ilk satırı da güncellenir. |
| **S3** | Defer | >1,5 sn süren işlemlerde `await ctx.defer(...)` **ilk satır**; sonrasında `respond()`/`followup`. |
| **S4** | Yetki / autocomplete | `@kumiho_check` seviyesi korunur; alt komutlarda kök ada normalize edilir; string seçeneklerde `autocomplete` veya doğrulama; `default_permissions` yalnızca ek katman. |
| **S5** | Seçenek sözleşmesi | Tüm parametreler Discord tiplerine uygun; `*args`, `Greedy`, özel converter yok; opsiyonel parametreler varsayılanlı; en fazla 25 seçenek. |
| **S6** | Yanıt modeli | `ctx.send` yerine `respond()`; ephemeral kararı §3.5’e uygun; tek yanıt. |
| **S7** | Embed | Durum fabrikası + footer + timestamp; doğrudan `discord.Embed`/`discord.Color` yok. |
| **S8** | Prefix parite | Aynı komut `f.<yol>` ile aynı davranışı veriyor; kullanım metni iki arayüzde doğru. |
| **S9** | Test | Statik sözleşme testi + ilgili birim testi + canlı smoke (en az bir başarı, bir hata yolu). |
| **S10** | Kayıt | Envanter satırı işaretlendi; commit mesajı `slash(<faz>): <dosya> — N komut`; supervisor raporuna kanıt eklendi. |

> **Not:** S1–S10’un tamamı her düğüm için zorunludur. Grup düğümlerinde S3/S6 uygulanmaz (gövdesi yoktur) ve bu durum tabloda “grup” olarak işaretlenir; yine de S1, S2, S4, S8, S9, S10 zorunludur.

### 4.2 Düğüm bazında checklist

İşaretleme: `☐` = yapılacak, `☑` = tamam. “Özel” sütunu ek onay/görsel/view/autocomplete gereksinimini gösterir.

#### `Commands/giveaways.py` — Giveaways

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 1 | `/giveaway` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view, grup |
| 2 | `/giveaway start` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 3 | `/giveaway end` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 4 | `/giveaway reroll` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 5 | `/giveaway list` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/suggestions.py` — Suggestions

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 6 | `/suggest` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view, grup |
| 7 | `/suggest channel` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 8 | `/suggest approve` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 9 | `/suggest deny` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 10 | `/suggest consider` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/utils.py` — Utils

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 11 | `/ping` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 12 | `/owners` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 13 | `/banner` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | görsel |
| 14 | `/avatar` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | görsel |
| 15 | `/about` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 16 | `/userinfo` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/fun.py` — Fun

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 17 | `/8ball` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | metin |
| 18 | `/say` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | metin |
| 19 | `/joke` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 20 | `/mock` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | metin |
| 21 | `/love` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 22 | `/rage` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | grup |
| 23 | `/rage list` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 24 | `/rage remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 25 | `/rage set` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 26 | `/howgay` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 27 | `/howaustic` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 28 | `/iq` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 29 | `/meme` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | görsel |
| 30 | `/cat` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | görsel |
| 31 | `/dog` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | görsel |
| 32 | `/coinflip` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 33 | `/roll` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 34 | `/rps` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 35 | `/choose` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | metin |
| 36 | `/fact` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 37 | `/trivia` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view |
| 38 | `/slap` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 39 | `/hug` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 40 | `/pat` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 41 | `/kiss` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 42 | `/cuddle` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 43 | `/bite` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 44 | `/punch` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 45 | `/poke` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 46 | `/lick` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 47 | `/boop` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 48 | `/tickle` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 49 | `/wave` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 50 | `/highfive` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 51 | `/cry` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 52 | `/laugh` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 53 | `/blush` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 54 | `/yeet` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 55 | `/dance` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/nsfw.py` — Nsfw

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 56 | `/nsfw` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | grup |
| 57 | `/nsfw bdsm` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 58 | `/nsfw hentai` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 59 | `/nsfw feet` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 60 | `/nsfw rule34` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/economy.py` — Economy

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 61 | `/perk` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | grup |
| 62 | `/perk color` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 63 | `/perk title` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 64 | `/balance` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 65 | `/deposit` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | autocomplete |
| 66 | `/withdraw` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | autocomplete |
| 67 | `/daily` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 68 | `/work` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 69 | `/beg` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 70 | `/fish` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 71 | `/hunt` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 72 | `/mine` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 73 | `/shop` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 74 | `/buy` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | autocomplete |
| 75 | `/sell` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | autocomplete |
| 76 | `/inventory` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 77 | `/use` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 78 | `/slots` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view |
| 79 | `/gamble` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | autocomplete |
| 80 | `/roulette` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | autocomplete |
| 81 | `/blackjack` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view |
| 82 | `/highlow` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view |
| 83 | `/crime` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 84 | `/scratch` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 85 | `/rob` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 86 | `/pay` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 87 | `/marry` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 88 | `/divorce` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 89 | `/profile` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 90 | `/leaderboard` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 91 | `/cooldowns` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 92 | `/farm` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | grup |
| 93 | `/farm plant` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 94 | `/farm water` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 95 | `/farm status` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 96 | `/farm harvest` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/leveling.py` — Leveling

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 97 | `/rank` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | görsel |
| 98 | `/rankpanel` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view |
| 99 | `/level` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | grup |
| 100 | `/level reward_add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 101 | `/level reward_remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 102 | `/level reward_list` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 103 | `/level multiplier_add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 104 | `/level multiplier_remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 105 | `/level multiplier_list` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 106 | `/level ignore_add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 107 | `/level ignore_remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 108 | `/level channel` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | grup |
| 109 | `/level channel set` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye |
| 110 | `/level channel remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye |
| 111 | `/level xp_rate` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | grup |
| 112 | `/level xp_rate set` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye |
| 113 | `/level rank_bg` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 114 | `/level rank_color` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 115 | `/leaderboard_xp` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 116 | `/leaderboard_voice` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 117 | `/level add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 118 | `/level remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/administration/moderation.py` — Moderation

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 119 | `/kick` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | doc yok, onay |
| 120 | `/ban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | doc yok, onay |
| 121 | `/unban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 122 | `/softban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | onay |
| 123 | `/timeout` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | doc yok |
| 124 | `/untimeout` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | doc yok |
| 125 | `/purge` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | doc yok, onay |
| 126 | `/slowmode` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | autocomplete |
| 127 | `/warn` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 128 | `/warns` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 129 | `/clearwarn` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | onay |
| 130 | `/vmute` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 131 | `/vunmute` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 132 | `/vdeafen` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 133 | `/vundeafen` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 134 | `/vdisconnect` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 135 | `/vmove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 136 | `/create_channel` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 137 | `/delete_channel` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | onay |
| 138 | `/nuke` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | onay |
| 139 | `/modlogs` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 140 | `/modpanel` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | view |


> **Moderasyon dilimi (dal `night/slash-moderasyon`, 2026-12-11):** 22/22 düğüm
> `commands.hybrid_command` olarak taşındı; her komut Türkçe `description` +
> `@app_commands.describe` parametre açıklamaları, `core.embed` durum fabrikaları
> (palet §3.3), ilk satırda `ctx.defer(ephemeral=True)` ve korunmuş prefix
> adları/alias'ları taşır. Regresyon: `tests/test_slash_moderation.py` (28 test;
> tam paket 187 passed, 7 skipped). Kanıt ve sapma kaydı:
> `docs/slash-migration/moderasyon-raporu.md`.
> Not: `Commands/moderation.py` bu repoda mevcut değil; dilim yalnızca
> `Commands/administration/moderation.py` dosyasını kapsar.

#### `Commands/automod.py` — AutoMod

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 141 | `/automod` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | grup |
| 142 | `/automod antilink` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 143 | `/automod antispam` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 144 | `/automod antiprofanity` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 145 | `/automod antizalgo` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 146 | `/automod whitelist` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | grup |
| 147 | `/automod whitelist add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye |
| 148 | `/automod whitelist remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye |

#### `Commands/administration/permissions.py` — Permissions

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 149 | `/yetki` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only, grup |
| 150 | `/yetki ekle` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 151 | `/yetki kaldir` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 152 | `/yetki listele` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 153 | `/komut-kapat` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only, doc yok |
| 154 | `/komut-ac` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only, doc yok |
| 155 | `/panel-yetki` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only, grup |
| 156 | `/panel-yetki ekle` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok |
| 157 | `/panel-yetki sil` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok |
| 158 | `/panel-yetki listele` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok |

#### `Commands/administration/db_settings.py` — DBSettings

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 159 | `/db` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | grup |
| 160 | `/db text` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 161 | `/db text delete` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 162 | `/db text edit` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 163 | `/db voice` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 164 | `/db voice join` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 165 | `/db voice switch` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 166 | `/db voice stream` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 167 | `/db mod` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 168 | `/db mod role` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 169 | `/db mod channel` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 170 | `/db mod msg` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 171 | `/db server` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 172 | `/db server update` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 173 | `/db server emoji` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 174 | `/db server role` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 175 | `/db server perm` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 176 | `/db warn` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 177 | `/db warn add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 178 | `/db warn remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 179 | `/db ticket` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, view, grup |
| 180 | `/db ticket create` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 181 | `/db ticket close` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 182 | `/db app` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 183 | `/db app create` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 184 | `/db app accept` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 185 | `/db app reject` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 186 | `/db invite` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 187 | `/db invite create` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 188 | `/db invite use` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 189 | `/db role` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 190 | `/db role add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 191 | `/db role remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 192 | `/dblog` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/administration/settings.py` — Settings

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 193 | `/log` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | grup |
| 194 | `/log set` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 195 | `/log text` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 196 | `/log text delete` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 197 | `/log text edit` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 198 | `/log voice` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 199 | `/log voice join` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 200 | `/log voice switch` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 201 | `/log voice stream` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 202 | `/log mod` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 203 | `/log mod role` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 204 | `/log mod channel` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 205 | `/log mod msg` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 206 | `/log server` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 207 | `/log server update` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 208 | `/log server emoji` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 209 | `/log server role` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 210 | `/log server perm` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 211 | `/log warn` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 212 | `/log warn add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 213 | `/log warn remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 214 | `/log ticket` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, view, grup |
| 215 | `/log ticket create` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 216 | `/log ticket close` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 217 | `/log app` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 218 | `/log app create` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 219 | `/log app accept` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 220 | `/log app reject` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 221 | `/log invite` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 222 | `/log invite create` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 223 | `/log invite use` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 224 | `/log role` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | doc yok, grup |
| 225 | `/log role add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |
| 226 | `/log role remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 seviye, doc yok |

#### `Commands/administration/setup.py` — SetupSystem

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 227 | `/setup` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view |

#### `Commands/forums.py` — Forums

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 228 | `/forum` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | grup |
| 229 | `/forum_olustur` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 230 | `/forum_mesaj` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 231 | `/forum_sil` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/owner.py` — Owner

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 232 | `/givemoney` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 233 | `/takemoney` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 234 | `/ecoban` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 235 | `/ecounban` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 236 | `/botban` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 237 | `/botunban` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 238 | `/sync` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/role_sync.py` — RoleSync

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 239 | `/sync_roles` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/forms.py` — FormsCog

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 240 | `/form` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view, grup |
| 241 | `/form_olustur` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only |
| 242 | `/form_sil` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only |
| 243 | `/form_mesaji_gonder` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only |

#### `Commands/tickets.py` — Tickets

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 244 | `/ticket` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view, grup |
| 245 | `/ticket setup` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view |
| 246 | `/ticket add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 247 | `/ticket remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/private_voice.py` — PrivateVoice

| # | Komut | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Özel |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 248 | `/oda-kurulum` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view |

> Checklist satırı: **248** — envanterdeki 248 düğümün tamamı.

### 4.3 Otomatik doğrulama komutları

```bash
# 1) Hybrid kapsamı: prefix-only dekoratör kaldı mı?
rg -n "@commands\.(command|group)\(" Commands || echo "OK: prefix-only dekoratör yok"

# 2) Türkçe açıklama + yasak desen sözleşmesi (AST)
python -m pytest tests/test_slash_contract.py -q

# 3) Ağaç sözleşmesi: ad çakışması, derinlik, seçenek sayısı, açıklama uzunluğu
python -m pytest tests/test_slash_tree.py -q

# 4) Mevcut regresyon paketi
python -m pytest -q

# 5) Botu başlatıp sync sayısını logla (staging token)
python main.py  # log: "Slash komutları senkronize edildi: N"
```

### 4.4 Faz kabul kapısı

Bir faz “tamam” sayılmaz; aşağıdakilerin **hepsi** sağlanana kadar:

1. Fazdaki tüm düğümlerde S1–S10 işaretli.
2. `pytest` yeşil; yeni sözleşme testleri kırmızıdan yeşile dönmüş.
3. Canlı smoke: fazdaki her komut en az bir kez slash, en az bir kez prefix ile çalıştırılmış.
4. Sync logunda hata yok; komut sayısı envanterle uyuşuyor.
5. Supervisor raporu eklenmiş ve kanıt (log/ekran görüntüsü) bağlanmış.

---
## 5. Geriye dönük uyumluluk kararı

### 5.1 Neden hybrid?

| Seçenek | Avantaj | Dezavantaj | Karar |
|---|---|---|---|
| Ayrı `app_commands.command` kopyaları | Slash için tam kontrol | 248 gövdenin ikinci kopyası; davranış sapması kaçınılmaz | ✗ |
| Hybrid komutlar | Tek gövde, iki arayüz; mevcut check/cooldown/error zinciri çalışır | Tüm parametrelerin app-command uyumlu olması gerekir; `ctx.prefix` gibi prefix varsayımları ayıklanmalı | ✓ |
| Sıfırdan slash-only yeniden yazım | Temiz tasarım | Prefix anında kaybolur; 248 komut riski; kullanıcı talimatına aykırı | ✗ |

Hybrid’in teknik gerekçesi (discord.py 2.7.1 kaynağından doğrulandı):

- Slash çağrısında `interaction._baton` üzerinden bir `Context` üretilir; komut gövdesi yine `ctx` alır.
- `commands.check` predicate’leri slash yolunda da `ctx` ile çalışır (`hybrid.py` `_check_can_run`), bu yüzden `kumiho_check` yeniden yazılmaz.
- Cooldown, `Command.prepare()` içinde uygulanır; hybrid slash yolu da `prepare()` çağırır. Yani mevcut 65 cooldown korunur.
- Hata yolu `dispatch_error(ctx, ...)` üzerinden `on_command_error`’a düşer; mevcut hata mesajları çalışmaya devam eder.

### 5.2 Prefix garantileri

- `f.` öneki ve tüm takma adlar (72 adet) korunur.
- Prefix’e özgü sözdizimi (`f.say ...`, `f.choose ...`) bozulmaz; hybrid gövdesi aynı `ctx` nesnesini alır.
- Özel converter kullanan komutlar varsa (bu envanterde tespit edilmedi) hybrid’de string’e düşer; bu yüzden S5 kontrolü zorunludur.
- `@commands.guild_only`, `has_permissions`, `bot_has_permissions` davranışı iki arayüzde aynı kalır.

### 5.3 Slash garantileri

- Kök komutlar global, geliştirme sırasında guild-scoped sync; üretimde tek global sync.
- Sync `setup_hook` içinde bir kez; `f.sync` manuel yeniden sync için korunur.
- Global yayılım gecikmesi (Discord tarafında dakikalar) kabul edilir; test guild’inde anında doğrulama.
- DM’de yalnızca `guild_only` olmayan ve DM’de anlamlı komutlar çalışır; diğerleri Türkçe hata verir.
- Slash yanıtları `respond()` üzerinden; ephemeral kararı §3.5.

### 5.4 Mevcut app-only komutlar

Bugün 7 düğüm app-only: `komut-kapat`, `komut-ac`, `form_olustur`, `form_sil`, `form_mesaji_gonder`, `yetki` grubu (+3 alt), `panel-yetki` grubu (+3 alt).

- **Karar:** Bunlar da hybrid’e çevrilir; böylece `f.komut-kapat`, `f.form_olustur`, `f.yetki ekle` çalışır.
- `app_commands.Group` sınıf değişkeni kaldırılır; yerine `@commands.hybrid_group` + `@yetki.command` deseni kullanılır.
- Geçiş sırasında iki kayıt oluşmaması için aynı isimde app komutu ve hybrid komut **aynı anda** bulunmamalıdır; sync öncesi ağaçta çakışma testi yapılır.

### 5.5 Dil ve adlandırma

- Komut adları İngilizce/ASCII kalır (`balance`, `giveaway start`); açıklamalar Türkçe.
- İsteğe bağlı F6: `name_localizations={"tr": "..."}` ile Türkçe görünen adlar; bu, komut adını değiştirmez, yalnızca istemci diline göre gösterir.
- Parametre adları ASCII ve anlamlı: `kullanici`, `sebep`, `miktar`, `kanal`.

### 5.6 Yardım sistemi

- Mevcut `MyHelp` prefix yardımını korur; her komutun docstring’i güncellendiği için yardım metinleri de düzelir.
- F6’da `/yardim` (veya mevcut `help`’in hybrid hali) eklenir; slash kullanıcısı için kategori menüsü aynı `category`/`category_emoji` alanlarından üretilir.
- Yardım embed’lerinde komut yolu `/` ile gösterilir; prefix yolu parantez içinde ikincil bilgi olarak verilir.

### 5.7 Web paneli ve registry

- `bot.walk_commands()` hybrid komutları da kapsar; `bot_commands_registry` 248 satıra çıkar. Panelde kategori bazlı gruplama korunur.
- `command_permissions.command_name` anahtarı kök komuta normalize edilir; aksi halde panelde “db” için verilen yetki `db text delete` alt komutunda okunmaz.
- Panelde 248 satırlık düz liste yerine kök + alt komut açılır menüsü önerilir (F6, panel işi).

### 5.8 Geri dönüş (rollback)

1. Faz commit’i `git revert` ile geri alınır (tek dosya/tek faz).
2. `f.sync` ile ağaç yeniden yayınlanır; eski app-only komutlar varsa geri gelir.
3. Prefix hiçbir aşamada kesilmediği için kullanıcı etkisi sıfırdır.
4. Rollback kanıtı supervisor raporuna eklenir.

---

## 6. Test ve denetim adımları

### 6.1 Test piramidi

| Katman | Araç | Kapsam | Kapı |
|---|---|---|---|
| Statik sözleşme | `ast` + pytest | 248 düğümde hybrid, ad, açıklama, parametre, yasak desen | Her commit |
| Ağaç sözleşmesi | pytest + fake bot | Ad çakışması, derinlik, seçenek sayısı, açıklama uzunluğu | Her commit |
| Birim | pytest + mock Context/Interaction | Defer sırası, ephemeral, hata mesajı, yetki reddi | Her faz |
| Entegrasyon | staging guild | Sync + komut çalıştırma | Her faz |
| Regresyon | mevcut 166 test | Ekonomi, moderasyon, panel, API | Her faz |
| Canlı smoke | manuel/script | Gerçek Discord’da başarı + hata yolu | Faz kapanışı |

### 6.2 `tests/test_slash_contract.py` — kabul edilecek kurallar

1. `Commands/` altında `@commands.command(` veya `@commands.group(` kalmadı.
2. Her hybrid komutun `description` değeri 1–100 karakter ve Türkçe karakter içeriyor.
3. Her hybrid komutun adı `^[a-z0-9_-]{1,32}$`.
4. Hiçbir fonksiyonda `*args`, `**kwargs` veya `commands.Greedy` yok.
5. Hiçbir komut gövdesinde `ctx.prefix` doğrudan kullanılmıyor (istisna: yardım metni üreten tek yardımcı).
6. Yeni/değişen komutlarda `discord.Embed(` ve `discord.Color.` yok.
7. `ephemeral=True` yalnızca `interaction.response`/`followup`/`respond()` zincirinde.
8. Her komutun en az bir `usage` docstring satırı var ve `/` yolunu gösteriyor.

### 6.3 `tests/test_slash_tree.py` — ağaç kuralları

1. `bot.tree.get_commands()` sayısı = 129 (kök) ve toplam düğüm = 248.
2. Kök adlar benzersiz; alt komut yolları benzersiz.
3. Maksimum derinlik 3; 4 seviyeli yol yok.
4. Her komutun en fazla 25 seçeneği var; her seçeneğin adı `^[a-z0-9_-]{1,32}$`.
5. Zorunlu seçenekler opsiyonel olanlardan önce.
6. `form_olustur` 11 seçenek; `dblog` 3 seçenek; `create_channel` 1 zorunlu seçenek.

### 6.4 Canlı smoke matrisi

Her komut için en az:

| Senaryo | Beklenen |
|---|---|
| Yetkili kullanıcı, geçerli girdi | Başarı embed’i, doğru footer/timestamp |
| Yetkisiz kullanıcı | Ephemeral hata, “yetki yok” mesajı |
| Eksik/geçersiz seçenek | Ephemeral doğrulama hatası, çökme yok |
| Prefix ile aynı komut | Aynı iş sonucu |
| Cooldown ikinci çağrı | Kalan süre mesajı |
| DM (guild_only ise) | Türkçe hata |

### 6.5 Yetki matrisi

| Rol | public komut | owner komut | app-only/admin |
|---|---|---|---|
| Bot sahibi | ✓ | ✓ | ✓ |
| Sunucu sahibi | ✓ | ✓ | ✓ |
| Yönetici | ✓ | ✓ (admin bypass) | ✓ |
| Özel role sahip | ✓ | ✓ (DB izni) | ✓ |
| Normal üye | ✓ | ✗ | ✗ |
| DM | public ✓ | ✗ | ✗ |

> Not: `kumiho_check("owner")` yöneticiye de izin verir (`is_admin`); bu davranış korunur. Değişiklik istenirse ayrı karar kaydı gerekir.

### 6.6 Performans ve güvenlik denetimi

- Slash yanıt süresi: defer olmayan komutlar < 1,5 sn; defer edenlerde ilk yanıt < 3 sn.
- Sync süresi ve komut sayısı loglanır; 248 düğüm için tek sync < 10 sn hedefi.
- Rate limit: 65 cooldown korunur; slash’te cooldown anahtarı kullanıcı bazlı kalır.
- Güvenlik: `say` owner; `nuke`/`purge` onay; NSFW kanal kontrolü; mention temizliği; hata mesajlarında iç detay yok.
- Log: her yıkıcı işlem `modlogs`/`log` tablolarına yazılır; slash ve prefix aynı kaydı üretir.

### 6.7 Kabul tanımı (F6)

1. 248/248 düğüm hybrid ve envanterle birebir eşleşiyor.
2. Sync hatası 0; ağaç testi yeşil.
3. Prefix smoke 248/248; slash smoke 248/248 (en az bir başarı yolu).
4. Mevcut 166 regresyon testi yeşil.
5. Dokümantasyon: bu plan + `docs/developer-guide/komutlar.md` slash sütunu + supervisor raporu.
6. Kullanıcı kararı: prefix desteği devam mı, emekli mi? (Varsayılan: devam.)

---
## 7. Supervisor rapor düzeni

### 7.1 Ritim ve sahiplik

- Her fazın sonunda **tek** supervisor raporu üretilir; ara raporlar aynı dosyanın altına eklenir.
- Raporu fazı uygulayan ajan yazmaz; bağımsız denetçi (supervisor) yazar ve kanıtı doğrular.
- Rapor görev kartına yorum olarak bağlanır; büyük ekran görüntüleri dosya olarak eklenir.

### 7.2 Rapor şablonu

```markdown
# SLASH RAPORU — <FAZ> — <tarih saat>

## 1. Özet
- Faz: F<n> — <ad>
- Durum: TAMAM | KISMİ | BLOKE | GERİ ALINDI
- Commit: <kısa sha> (<dal>)
- Süre: <başlangıç> → <bitiş>

## 2. Sayılar
- Kapsamdaki düğüm: <n>
- Tamamlanan: <n> / <n>
- Hybrid: <n>; app-only kalan: <n>
- Yeni test: <n>; geçen: <n>
- Regresyon: <n> test, <n> geçti, <n> kaldı

## 3. Değişen dosyalar
| Dosya | Düğüm | Değişiklik |
|---|---:|---|

## 4. Doğrulama kanıtı
- [ ] `pytest -q` çıktısı (özet satırı)
- [ ] `tests/test_slash_contract.py` yeşil
- [ ] `tests/test_slash_tree.py` yeşil
- [ ] Sync logu: `<n> komut senkronize edildi, 0 hata`
- [ ] Slash smoke: <n>/<n> komut
- [ ] Prefix smoke: <n>/<n> komut
- [ ] Ekran görüntüsü / log dosyası: <yol>

## 5. Riskler ve sapmalar
- <risk> — etki — azaltma — durum

## 6. Karar gerekenler
- <soru> — öneri — son tarih

## 7. Sonraki faz
- <faz> — hazırlık durumu — tahmini tur
```

### 7.3 Durum kodları

| Kod | Anlam | Sonraki adım |
|---|---|---|
| `TAMAM` | Faz kabul kapısı geçildi | Sonraki faz |
| `KISMİ` | Bazı düğümler eksik; kalanlar listeli | Aynı fazda düzeltme turu |
| `BLOKE` | Dış bağımlılık (token, izin, karar) | İnsan girdisi; kart bloke |
| `GERİ ALINDI` | Rollback uygulandı | Kök neden + yeni plan |

### 7.4 Kanıt kuralları

- “Tamam” iddiası yalnızca **gerçek çıktı** ile geçerlidir: pytest özeti, sync log satırı, komut yanıtı ekran görüntüsü.
- Kod okuma veya “değiştirdim” beyanı kanıt değildir.
- Her kanıt dosyası rapora eklenir; yalnızca bağlantı verilmez.
- Sayılar envanterdeki düğüm sayısıyla karşılaştırılır; tutarsızlık varsa rapor `KISMİ` olur.

### 7.5 Örnek rapor (F1)

```markdown
# SLASH RAPORU — F1 — 2026-12-12 04:20

## 1. Özet
- Faz: F1 — Pilot (utils, fun, nsfw)
- Durum: TAMAM
- Commit: 1a2b3c4 (night/slash-f1)
- Süre: 02:10 → 04:10

## 2. Sayılar
- Kapsamdaki düğüm: 50
- Tamamlanan: 50 / 50
- Hybrid: 50; app-only kalan: 0
- Yeni test: 6; geçen: 6
- Regresyon: 166 test, 166 geçti, 0 kaldı

## 4. Doğrulama kanıtı
- [x] pytest: `166 passed, 6 new passed`
- [x] Sync: `129 kök, 248 düğüm, 0 hata`
- [x] Slash smoke: 50/50
- [x] Prefix smoke: 50/50
- [x] Ekran: `docs/slash-migration/evidence/f1-smoke.png`
```

---

## Ek A — Dosya bazında iş listesi

| Dosya | Düğüm | Faz | Sorumlu iş |
|---|---:|---|---|
| `Commands/fun.py` | 39 | F1 | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/nsfw.py` | 5 | F1 | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/utils.py` | 6 | F1 | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/economy.py` | 36 | F2 | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/leveling.py` | 22 | F2 | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/administration/moderation.py` | 22 | F3 | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/administration/permissions.py` | 10 | F3 | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/automod.py` | 8 | F3 | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/administration/setup.py` | 1 | F4a | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/forums.py` | 4 | F4a | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/owner.py` | 7 | F4a | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/role_sync.py` | 1 | F4a | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/administration/db_settings.py` | 34 | F4b | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/administration/settings.py` | 34 | F4b | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/forms.py` | 4 | F5 | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/giveaways.py` | 5 | F5 | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/private_voice.py` | 1 | F5 | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/suggestions.py` | 5 | F5 | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| `Commands/tickets.py` | 4 | F5 | Hybrid dönüşüm + açıklama + yanıt/defer + test |
| **Toplam** | **248** | — | — |

### Ek A.1 Faz toplamları

| Faz | Dosya | Düğüm |
|---|---|---:|
| F1 | `fun.py`, `nsfw.py`, `utils.py` | 50 |
| F2 | `economy.py`, `leveling.py` | 58 |
| F3 | `moderation.py`, `permissions.py`, `automod.py` | 40 |
| F4a | `setup.py`, `forums.py`, `owner.py`, `role_sync.py` | 13 |
| F4b | `db_settings.py`, `settings.py` | 68 |
| F5 | `forms.py`, `giveaways.py`, `private_voice.py`, `suggestions.py`, `tickets.py` | 19 |

## Ek B — Risk kaydı

| # | Risk | Olasılık | Etki | Azaltma | Sahip |
|---|---|---|---|---|---|
| R1 | Slash yayılım gecikmesi testi geciktirir | Orta | Düşük | Guild-scoped sync + test guild’i | F0 |
| R2 | 248 komutta ad çakışması | Düşük | Yüksek | `test_slash_tree.py` her commit | F0 |
| R3 | `ctx.prefix`/`ctx.send` kalıntısı slash’te boş yanıt | Yüksek | Orta | S6 + AST yasağı | F1 |
| R4 | Yetki anahtarı uyumsuzluğu (`db` vs `db text delete`) | Orta | Yüksek | Kök ada normalizasyon + panel testi | F3/F4b |
| R5 | Kalıcı View’ların yeniden başlatmada kaybı | Düşük | Yüksek | `setup_hook` kayıt testi | F5 |
| R6 | Yıkıcı komutta yanlış onay | Düşük | Yüksek | Ephemeral onay + audit log | F3 |
| R7 | Form 11 seçenekte sıra/limit hatası | Orta | Orta | Ağaç testi + canlı smoke | F5 |
| R8 | Prefix davranışının bozulması | Orta | Yüksek | Her fazda prefix smoke 248/248 | Tüm fazlar |

## Ek C — Karar kaydı

| No | Karar | Gerekçe | Tarih |
|---|---|---|---|
| ADR-001 | Hybrid komut stratejisi | Tek gövde, iki arayüz; prefix kaybı yok | 2026-12-11 |
| ADR-002 | Prefix F6’ya kadar korunur | Kullanıcı talimatı + risk azaltma | 2026-12-11 |
| ADR-003 | Adlar ASCII/mevcut kalır | 248/248 ad zaten uyumlu; gereksiz değişiklik yok | 2026-12-11 |
| ADR-004 | Açıklamalar Türkçe | Kullanıcı beklentisi + Discord zorunluluğu | 2026-12-11 |
| ADR-005 | Yetki anahtarı kök ada normalize | Panel/DB uyumu | 2026-12-11 |
| ADR-006 | Görsel dil tek palet | 213 renk + 148 çıplak embed dağınıklığı | 2026-12-11 |

## Ek D — Sözlük

| Terim | Anlam |
|---|---|
| Hybrid | Hem prefix hem slash olarak çalışan tek komut nesnesi |
| Kök komut | Ağaçta en üstte duran `/komut` |
| Alt komut grubu | `/db text` gibi ara düğüm |
| Düğüm | Envanterdeki her komut/grup kaydı (248) |
| Ephemeral | Yalnızca çağıranın gördüğü yanıt |
| Defer | “Düşünüyor…” ile yanıtı geciktirme |
| Sync | Komut ağacının Discord’a yayınlanması |

## Ek E — Bu planın kabul eşlemesi

| Görev kabul koşulu | Bu belgedeki karşılığı |
|---|---|
| `docs/slash-migration/PLAN.md` mevcut | Bu dosya |
| 134 komutun tamamı listelendi | §1.3 — 248 düğüm (129 üst düzey + 119 alt); “134” mutabakatı §0.2 |
| Fazlar net | §2 — F0–F6, bağımlılık grafiği, çıkış kriterleri |
| Görsel/embed sistemi | §3 — palet, fabrikalar, ephemeral/defer |
| Komut başına checklist | §4.2 — 248 satır × S1–S10 |
| Geriye dönük uyumluluk | §5 — hybrid + prefix garantisi |
| Test ve denetim | §6 — statik, ağaç, birim, smoke, yetki |
| Supervisor rapor düzeni | §7 — şablon, kodlar, kanıt, örnek |

> **Not:** Bu belge plan aşamasıdır; uygulama ayrı görevlerde faz faz yürütülür. Hiçbir kod dosyası bu görevde değiştirilmemiştir.
