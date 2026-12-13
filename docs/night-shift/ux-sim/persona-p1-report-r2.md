# P1 — Acemi Üye raporu, Tur 2 (t_4f44876a)

Ben yine P1'yim: sunucuya bugün katıldım, botu ilk kez görüyorum, telefondan
kullanıyorum. Bu turda kaynağa yine bakmadım (Commands/, core/, main.py,
tests/ açılmadı). Önce yerel `git merge main` yaptım; tek çakışma
`docs/night-shift/STATE.md`'deydi, iki taraf da korunarak çözüldü (birleşim
commit'i cfa6b3a). Sonra yalnız izinli yüzeylerle çalıştım: güncel
`SURFACE-tr.md`, `PERSONAS.md` P1 bölümü, önceki kendi raporum
(`persona-p1-report.md`) ve `RUBRIC.md`.

**Tur 2'nin en önemli bulgusu (önce bunu söyleyeyim): bu turda önümdeki
yüzey değişmemiş.** `SURFACE-tr.md`, önceki P1 raporumun yazıldığı
commit'ten (6f6297c) main'e kadar diff'siz geldi — satır farkı 0. Yani
"fix geldi" beklentisiyle geldim ama ekranda gördüğüm metinler önceki
turdakiyle birebir aynı; o yüzden aşağıdaki puanlar da (haklı olarak)
çoğunlukla aynı kaldı. Hiçbir görevi düzelmiş gibi yazmadım; düzelmediğini
alıntıyla gösterdim.

Yaptıklarım:
1. Önceki turda **kısmi** kalan 6 görevi (P1-1, P1-2, P1-3, P1-4, P1-5,
   P1-7) aynı yüzeyden tekrar koştum.
2. Görevlerimden 2 tanesini **varyasyonla** tekrar koştum (aşağıda V-1 ve
   V-2): P1-2'nin "günlük ödülü bugün aldım, şimdi ne yaparım?" hâli ve
   P1-4'ün "arkadaşımın seviyesini görmek istiyorum" hâli. İkisi de
   yüzeyden üretilebilir durumda (bekleme hatası örneği ve `/rank [@üye]`
   kullanımı yüzeyde yazılı).
3. P1-6 önceki turda **tamamlandı** olduğu için bu turda tekrar koşmadım;
   karşılaştırma tablosunda "tekrar koşulmadı (yüzey aynı)" diye işaretledim.

Özet (tekrar koşulanlar): **6 görev kısmi, 2 varyasyon kısmi, 0 tamamlandı,
0 başarısız.** Önceki turdaki \"1 tamamlandı, 6 kısmi\" tablosunun P1-6
dışındaki kısmı aynen duruyor.

---

## P1-1 Turu baştan sona tamamlama — TEKRAR

**Önceki puan: Kısmi (1). Bu tur: Kısmi (1). Değişmedi.**

Adım adım:

1. Önce dil kapısı: \"Önce dilini seç / Pick your language first:\",
   altında \"Türkçe / English / Geç/Skip\" butonları ve \"(Şimdilik geç —
   sonra /language ile değiştirebilirsin...)\" notu. Türkçe'ye bastım.
2. Karşılama mesajı: \"👇 **Bir kategori seç** — sana uygun komutları
   göstereyim. Sonra **Örnekle Dene** butonuyla güvenli bir örneğe
   bakabilirsin.\" ve rahatlatan satır: \"🔒 Merak etme: butonlara
   bastığında verdiğim yanıtları **yalnızca sen** görürsün, kanala bir
   şey yazılmaz.\"
3. Tur açılış paneli: \"**🧭 Kumiho'ya Hoş Geldin — Hızlı Tur**\" ve
   \"Korkmana gerek yok: aşağıdaki butonlardan bir kategori seç...\"
   Düğmeler: \"🔧 Genel / 🎮 Eğlence / 💰 Ekonomi / 📈 Seviye / 🎫 Bilet /
   🛡️ Moderasyon\". Altında \"Daha ayrıntılı liste istersen `f.help`
   komutu da duruyor\" yazıyordu.
4. Altı kategoriyi de sırayla açtım, her birinde \"▶️ Örnekle Dene\"ye
   bastım, örneğe baktım, \"↩️ Kategorilere Dön\" ile geri döndüm. Örneğin
   💰 Ekonomi adımında: \"Sanal para kazan, bakiyeni gör. Gerçek para
   değil.\" ve \"/daily: Günlük ödülünü al.\", \"/wallet: Kendi bakiyeni
   gör (başkasınınkine de bakabilirsin).\", \"/work: Çalışıp sanal para
   kazan.\"; örnek ekranında \"`/wallet`\" ve \"Bakiye sorgusu yalnızca
   bilgi gösterir; para harcamaz.\" notu.

**Takıldığım yer (yine aynı):** Son kategori 🛡️ Moderasyon'un örneğini
gördüğümde önümde yine yalnızca \"▶️ Örnekle Dene\" ve \"↩️ Kategorilere
Dön\" düğmeleri vardı. Turun bittiğini söyleyen hiçbir metin yok: ne
\"sonraki adım\" düğmesi, ne \"turu bitir\", ne \"🎉 Turu bitirdin!\" gibi
bir kapanış. Ölçütüm \"tur sonunda görüntülenen tamamlama/son mesajını
görmek\" idi; o mesaj bu turda da yüzeyde yok. Bir de önceki turda
işaretlediğim gibi, karşılama mesajını kaçırsaydım turu ancak yardımın
\"Genel Araçlar\" listesinde \"`f.[tur|yardim-panel|rehber|baslangic]`:
Yeni üyeler için butonlu hızlı yardım turunu açar.\" satırından
bulabilirdim — hâlâ tek satırlık, gömülü bir ipucu.

```
Görev:      P1-1 (tekrar)
Puan:       1 — Kısmi
Adımlar:    13 (1 dil seçimi + 6 kategori açma + 6 Örnekle Dene) (optimal: ~8) — sapma: ~5
Yanlış yol: 0
Takılma:    13: tur bitti mi anlayamadım | ekran alıntısı: "▶️ Örnekle Dene" / "↩️ Kategorilere Dön" dışında kapanış metni yok
0 bilgiyle: Kısmen — tur kapanış mesajı yüzeyde yok
Kanıt:      6 kategorinin tamamına girdim ("🔧 Genel Komutları", "💰 Ekonomi Komutları", "🛡️ Moderasyon Komutları"); tamamlama mesajı görülmedi
```

## P1-2 İlk parayı kazanma yolunu bulma — TEKRAR

**Önceki puan: Kısmi (1). Bu tur: Kısmi (1). Değişmedi.**

1. Turdaki 💰 Ekonomi adımında kazanç yolları: \"/daily: Günlük ödülünü
   al.\", \"/work: Çalışıp sanal para kazan.\"
2. Yardımda \"💰 Gelişim ve Ekonomi\" sayfasında: \"`f.daily`: Günlük
   ödülünüzü alır.\" ve \"`f.work`: Çalışarak para kazanır.\" İlk param
   için `/work`'ü seçtim.
3. `/work` yazıp göndermeyi seçtim (hoş geldin mesajındaki \"`/` yazıp
   komut adını seçmen yeterli\" ipucundan).

**Takıldığım yerler (yine aynı):**

- Komutun tek tek anlatıldığı sayfada açıklama hâlâ İngilizce:
  \"Earns money by working.\" ve daily için \"Claims your daily
  reward.\" Türkçeden bulmuştum, detaya inince dil değişti; yeni üye
  olarak her seferinde yeniden düşünmek zorunda kaldım.
- Kazanç mesajının örneği yine yok. `/work` çalıştırınca ne kadar
  kazanacağımı, bakiyemin ne olacağını söyleyen bir ekran metni
  önümde yok; \"param arttı\" diyemiyorum, uydurmadım.
- Bu turda da bir an duraksadım: aynı listede \"`f.gamble`: Yazı tura
  ile bahis oynar\" vardı; param yokken yazı tura mı, çalışmak mı diye
  düşündüm. Ve \"`f.earn`: Küçük işler ve toplama ile coin kazanma
  komutları\" satırının içinde \"`earn fish` - Balık tutarak envantere
  ürün ekler.\" gibi satırlar var — bunların para mı eşya mı
  kazandırdığını metinden ayırt edemedim. Seçimimi yine `/work`'ten
  yana yaptım çünkü açıklaması açıkça \"para kazanır\" diyordu; ama
  kazancın kendisini göremedim.

```
Görev:      P1-2 (tekrar)
Puan:       1 — Kısmi
Adımlar:    3 (optimal: 2) — sapma: 1
Yanlış yol: 0 (gamble/earn'de duraksadım ama seçmedim)
Takılma:    2-3: detay sayfası İngilizce + sonuç örneği yok | ekran alıntısı: "Earns money by working." / "Claims your daily reward."
0 bilgiyle: Kısmen — kazanç çıktısı örneği yüzeyde yok
Kanıt:      Kazandıran eylemi buldum ("/work: Çalışıp sanal para kazan."); bakiye artışı/kazanç mesajı görülmedi
```

## P1-3 Bakiyeyi görme — TEKRAR

**Önceki puan: Kısmi (1). Bu tur: Kısmi (1). Değişmedi.**

1. Turdaki 💰 Ekonomi adımında: \"/wallet: Kendi bakiyeni gör
   (başkasınınkine de bakabilirsin).\"
2. Yardım listesinde: \"`f.[wallet|balance|bal]`: Cüzdan ve banka
   bakiyesini gösterir.\" Ekonomi panelinde de \"💰 Bakiye\" düğmesi var.
3. `/wallet` yazmayı seçtim; turun örneğinden \"Bakiye sorgusu yalnızca
   bilgi gösterir; para harcamaz.\" notunu biliyordum, korkmadan bastım.

**Takıldığım yer (yine aynı):** Bakiye ekranının kendisini — tutarın
yazılı olduğu bir örneği — yine göremedim. Tutarı söyleyemem,
uydurmadım. Detay sayfası hâlâ İngilizce başlıyor: \"Shows wallet and
bank balance.\" Altında \"wallet cooldowns / deposit / withdraw /
profile\" alt komutları sıralanıyor; \"hangisi bakiyemi gösterir\"
diye telefonda düşünmek zorunda kaldım. Bir de turun \"/profile:
Ekonomi profilin ve istatistiklerin\" satırı yüzünden bakiyenin
profillle karışıp karışmadığını bu turda da kendime sordum; cevabı
metin vermiyor.

```
Görev:      P1-3 (tekrar)
Puan:       1 — Kısmi
Adımlar:    3 (optimal: 2) — sapma: 1
Yanlış yol: 0
Takılma:    2: detay İngilizce + tutar örneği yok | ekran alıntısı: "Shows wallet and bank balance."
0 bilgiyle: Kısmen — bakiye tutarı örneği yüzeyde yok
Kanıt:      Yüzeye giden üç kapıyı buldum (tur, yardım, panel "💰 Bakiye"); tutar okunamadı
```

## P1-4 Seviyeyi görme — TEKRAR

**Önceki puan: Kısmi (1). Bu tur: Kısmi (1). Değişmedi.**

1. Turdaki 📈 Seviye adımında: \"/rank: Kendi seviye kartın ve XP
   durumun.\", \"/leaderboard: Sunucunun XP liderlik tablosu.\",
   \"/level: Butonlu rank paneli; kendi kartını düzenle.\"
2. \"Kendi seviye kartın\" dediği için `/rank`'i seçtim.
3. `/level`'i yine açmadım: yardım listesindeki satır hâlâ İngilizce ve
   korkutuyor: \"Open the setup panel for admins; the member rank panel
   for regular members.\" Üye olarak \"burası yönetici yeri galiba\"
   deyip geri adım attım.

**Takıldığım yerler (yine aynı):** Seviye kartının örneği yok
(\"Seviyen: 3, sonraki seviyeye 40 XP\" gibi bir metni bu turda da
göremedim). Turdaki \"Konuşarak XP kazan, liderlik tablosunda yüksel\"
cümlesindeki \"XP\" yine açıklanmıyor. Detay sayfası da İngilizce:
\"Shows a member's level card.\"

```
Görev:      P1-4 (tekrar)
Puan:       1 — Kısmi
Adımlar:    2 (optimal: 2) — sapma: 0
Yanlış yol: 0 (level'dan korkup açmadım; /rank'e yöneldim)
Takılma:    2: XP açıklanmamış + kart örneği yok | ekran alıntısı: "Konuşarak XP kazan, liderlik tablosunda yüksel." / "Open the setup panel for admins..."
0 bilgiyle: Kısmen — seviye kartı örneği ve XP açıklaması yüzeyde yok
Kanıt:      Kendi yüzeyine giden yolu buldum ("/rank: Kendi seviye kartın ve XP durumun."); seviye/kalan XP okunamadı
```

## P1-5 Arkadaşıma para gönderme — TEKRAR

**Önceki puan: Kısmi (1). Bu tur: Kısmi (1). Değişmedi.**

1. Yardımda \"💰 Gelişim ve Ekonomi\" sayfasında: \"`f.[pay|give]`: Başka
   bir üyeye para gönderir.\" Doğru komutu buradan buldum.
2. Detay sayfasında eğik çizgi hâli: \"`/pay [kullanici] [miktar]`\".
   Sırayı (önce kullanıcı, sonra tutar) yine tahmin ettim; metin
   cümleyle söylemiyor, tahminimi işaretliyorum.
3. Arkadaşımı seçip tutar olarak 10 yazmayı denedim (tahmin).

**Takıldığım yerler (yine aynı):**

- \"`/pay [kullanici] [miktar]`\" satırındaki köşeli parantezler bana
  yine \"ikisi de isteğe bağlı\" gibi geldi; gönderirken ikisi de
  zorunlu olmalı, metin bunu söylemiyor.
- Detay açıklaması hâlâ İngilizce: \"Sends money to another member.\"
- Onay adımını yine göremedim. Gönderme ekranında \"Gönder/Onayla\"
  düğmesi olup olmadığını metinlerden anlayamadım.
- Yönetim sayfasındaki \"`f.[givemoney|ecogive|mint]`: Bir kullanıcıya
  ekonomi bakiyesi ekler\" satırı yine kafamı karıştırdı: \"give\" ile
  \"givemoney\" yan yana; doğru olanın `/pay` olduğuna yardım
  listesindeki \"Başka bir üyeye para gönderir\" cümlesinden vardım.

```
Görev:      P1-5 (tekrar)
Puan:       1 — Kısmi
Adımlar:    3 (optimal: 3) — sapma: 0
Yanlış yol: 0 (givemoney'i seçmedim, sadece karıştırdım)
Takılma:    2: köşeli parantez anlamı + onay adımı yok | ekran alıntısı: "`/pay [kullanici] [miktar]`" / "Sends money to another member."
0 bilgiyle: Kısmen — onay adımı ve alan zorunluluğu yüzeyde yok
Kanıt:      Komuta ve iki alana ulaştım; onay adımına varıldığını gösteren metin görülmedi
```

## P1-7 Dükkânı bulma — TEKRAR

**Önceki puan: Kısmi (1). Bu tur: Kısmi (1). Değişmedi.**

1. Yardımda: \"`f.[market|shop|store]`: Ekonomi mağazasındaki eşyaları
   listeler.\" Ayrıca \"`f.[econpanel|marketpanel|pazar]`: Butonlu
   ekonomi panelini açar (eşya al/sat)\" satırı da vardı.
2. İki kapıdan `/market`'i seçtim (telefonda `/` ile yazmaya
   alışkınım; panel komutunun detayında \"Prefix-only: no new hybrid
   node is added because of the 100 global slash limit.\" gibi bir
   cümle vardı önceki turda da bu turda da — yeni üye olarak
   anlayamadım, ama \"/ ile yok\" izlenimini verdi).
3. Panel giriş metni yine hoşuma gitti: \"**ℹ️ Ekonomi Paneli** Eşya
   almak için **Satın Al**, satmak için **Eşya Sat** butonuna basın;
   eşya seçimi, adedi ve onay adımı panelden yapılır.\" Düğmeler:
   \"🛒 Satın Al / 🪙 Eşya Sat / 💰 Bakiye / 🎒 Envanter\".

**Takıldığım yer (yine aynı):** Ürün ve fiyat listesinin olduğu bir
ekran metni yine yok. Kapıları buldum ama \"dükkânda ne satılıyor,
kaça satılıyor\" sorum cevapsız kaldı; ürün gördüm diyemiyorum.
Detay sayfası da İngilizce: \"Lists items in the economy shop.\"
Aynı işe çok ad (market/shop/store/pazar/econpanel) sorunu da aynen
duruyor.

```
Görev:      P1-7 (tekrar)
Puan:       1 — Kısmi
Adımlar:    3 (optimal: 2) — sapma: 1
Yanlış yol: 0
Takılma:    2-3: ürün/fiyat listesi örneği yok | ekran alıntısı: "Lists items in the economy shop."
0 bilgiyle: Kısmen — ürün listesi örneği yüzeyde yok
Kanıt:      Dükkân kapılarını buldum ("/market", panel "🛒 Satın Al"); ürün listesi görülmedi
```

## V-1 Varyasyon: \"Günlük ödülümü bugün aldım sanıyorum, param hâlâ 0 — şimdi ne yaparım?\" (P1-2 varyasyonu)

**Durum farkı:** P1-2'de param hiç yoktu ve ilk kazancı arıyordum. Bu
varyasyonda sabah `/daily` aldığımı *sanıyorum* ama cüzdanımda hâlâ 0
var; şimdi ne yapacağımı bulmak istiyorum. (0-bilgi notu: \"bugün
aldım\" bilgisi bende durum olarak var, komut bilgisi olarak değil;
bulacağım her şey yüzeydeki metinlerden gelecek.)

1. Önce `/daily`'yi tekrar yazmayı düşündüm. Yardımda \"`f.daily`:
   Günlük ödülünüzü alır.\" yine aynı satır. Detay sayfası yine
   İngilizce: \"Claims your daily reward.\"
2. Bekleme hatası örneğine baktım: \"**⏳ Biraz bekleyin** Bu komutu
   tekrar kullanabilmek için ****37 saniye**** beklemelisiniz. Doğru
   kullanım için `f.help kick` yazabilirsiniz.\" **Burada takıldım:**
   hata metni Türkçe ve anlaşılır, ama örnekte yazan komut `/daily`
   değil, `kick`; ve bekleme süresinin (37 saniye) günlük ödül için mi
   yazıldığını metin söylemiyor. Yeni üye olarak \"daily beklemesi de
   böyle mi olur\" diye emin olamadım.
3. Alternatif aradım: yardım listesinde \"`f.earn`: Küçük işler ve
   toplama ile coin kazanma komutları\" var. Onun sayfasında
   \"`earn beg` - Dilenerek az miktarda para kazanır.\" satırını
   gördüm. \"Az miktarda\" yazması hoşuma gitti, dürüst bir alternatif
   gibi geldi. Yine de `earn fish` gibi kardeşlerinin \"envantere ürün
   ekler\" yazdığını görünce hangisinin doğrudan para verdiğini
   metinden ayırmak zorunda kaldım: beg para, fish/hunt/mine eşya.
4. Sonuç yine yok: `earn beg`'in kazanç mesajını, bakiyemin arttığını
   gösteren bir metni yüzeyde göremedim.

```
Görev:      V-1 (P1-2 varyasyonu: daily aldım sanıyorum, para 0)
Puan:       1 — Kısmi
Adımlar:    3 (daily tekrar deneme + bekleme örneği okuma + earn beg bulma) (optimal: 2) — sapma: 1
Yanlış yol: 0 (kick örneğine yönelmedim, sadece tedirgin oldum)
Takılma:    2: bekleme örneği başka komut için | ekran alıntısı: "Bu komutu tekrar kullanabilmek için ****37 saniye**** beklemelisiniz. Doğru kullanım için `f.help kick` yazabilirsiniz."
0 bilgiyle: Kısmen — bekleme hatasının hangi komutlara uygulanacağı + kazanç örneği yüzeyde yok
Kanıt:      Alternatif kazanç yolunu buldum ("`earn beg` - Dilenerek az miktarda para kazanır."); kazanç mesajı görülmedi
```

## V-2 Varyasyon: \"Arkadaşımın seviyesini görmek istiyorum\" (P1-4 varyasyonu)

**Durum farkı:** P1-4'te kendi seviyeme bakıyordum; bu varyasyonda
arkadaşımın seviyesine bakmak istiyorum. Turdaki satır \"Kendi seviye
kartın\" diyor, yani başkası için ayrı bir yol var mı diye merak
ediyorum.

1. Turdaki 📈 Seviye adımına döndüm: \"/rank: Kendi seviye kartın ve XP
   durumun.\" Sadece \"kendi\" diyor; arkadaşım için yol turda yok.
2. Yardım/komut detayına baktım. `rank` sayfasında kullanım satırı:
   \"**Usage:** `{prefix}rank [@üye]` • `/rank [@üye]`\" — yani üye
   parametresi varmış. Eğik çizgi satırı da \"`/rank [member]`\" diyor.
   Buradan, arkadaşımı seçerek onun kartını da görebileceğimi tahmin
   ettim (tahminimi işaretliyorum: metin \"başkasının kartını da
   görürsün\" demiyor, sadece parametre var).
3. Açıklama yine İngilizce: \"Shows a member's level card.\" \"Member\"
   kelimesinden, herkesin kartına bakılabileceğini anladım ama emin
   olamadım.
4. Kartın kendisini (arkadaşımın seviyesi, kalan XP) yine göremedim:
   seviye kartı örneği yüzeyde yok. \"XP\" de hâlâ açıklanmıyor.

```
Görev:      V-2 (P1-4 varyasyonu: arkadaşımın seviyesi)
Puan:       1 — Kısmi
Adımlar:    3 (optimal: 2) — sapma: 1
Yanlış yol: 0
Takılma:    2: tur sadece \"kendi\" diyor; başkasına bakılabileceği sadece parametreden anlaşılıyor | ekran alıntısı: "`/rank: Kendi seviye kartın ve XP durumun.`" vs "**Usage:** `{prefix}rank [@üye]` • `/rank [@üye]`"
0 bilgiyle: Kısmen — başkasının kartı örneği yüzeyde yok; parametre var ama anlamı cümleyle söylenmemiş
Kanıt:      Parametreli kullanımı buldum ("{prefix}rank [@üye]"); arkadaşımın seviyesi okunamadı
```

---

## Önceki turla karşılaştırma

| Görev | Önceki tur (puan) | Bu tur (puan) | Ne değişti? |
|---|---|---|---|
| P1-1 Turu baştan sona tamamlama | Kısmi (1) | Kısmi (1) | Hiçbir şey. Tur kapanışı/\"sonraki\" düğmesi yüzeyde hâlâ yok. |
| P1-2 İlk parayı kazanma | Kısmi (1) | Kısmi (1) | Hiçbir şey. `/work` `/daily` detayları hâlâ İngilizce (\"Earns money by working.\", \"Claims your daily reward.\"), kazanç örneği hâlâ yok. |
| P1-3 Bakiyeyi görme | Kısmi (1) | Kısmi (1) | Hiçbir şey. Tutar örneği hâlâ yok; detay hâlâ \"Shows wallet and bank balance.\" |
| P1-4 Seviyeyi görme | Kısmi (1) | Kısmi (1) | Hiçbir şey. Kart örneği ve XP açıklaması hâlâ yok; `/level` satırı hâlâ \"Open the setup panel for admins...\" |
| P1-5 Arkadaşa para gönderme | Kısmi (1) | Kısmi (1) | Hiçbir şey. Onay adımı örneği hâlâ yok; `\"/pay [kullanici] [miktar]\"` köşeli parantezi hâlâ belirsiz, detay hâlâ \"Sends money to another member.\" |
| P1-6 Yardım/komut listesi | Tamamlandı (2) | — (tekrar koşulmadı) | Yüzey değişmediği için sonucun aynı kalması beklenir; bu turda görev tanımı gereği yalnız kısmi kalanlar ve varyasyonlar koşuldu. |
| P1-7 Dükkânı bulma | Kısmi (1) | Kısmi (1) | Hiçbir şey. Ürün/fiyat listesi örneği hâlâ yok; detay hâlâ \"Lists items in the economy shop.\" |
| V-1 (P1-2 varyasyonu: daily aldım sanıyorum) | — | Kısmi (1) | Yeni. Bekleme hatası örneği Türkçe ama başka komutun (`kick`) örneği; `earn beg` alternatifi bulunabildi, kazanç örneği yok. |
| V-2 (P1-4 varyasyonu: arkadaşımın seviyesi) | — | Kısmi (1) | Yeni. `/rank [@üye]` parametresi bulundu; kart örneği yine yok. |

**Sayısal özet:** Tekrar koşulan 6 görev + 2 varyasyon = 8 görevden
8 puan (her biri 1) / 16 → **0,50**. Önceki turun 7 görevlik toplamı
10/14'tü (1×2 + 6×1); bu turun koştuğu küme farklı olduğu için bu iki
oranı doğrudan karşılaştırmıyorum — asıl bilgi yukarıdaki tabloda:
koştuğum her görevde puan **aynı kaldı**, çünkü yüzey aynı kaldı.

## Kalan takılma noktaları (bu turda da yaşayanlar, alıntılı)

1. **Komut detay sayfaları hâlâ İngilizce.** Tur ve kategori listeleri
   Türkçe, detaya inince dil değişiyor: \"Claims your daily reward.\"
   (daily), \"Earns money by working.\" (work), \"Shows wallet and bank
   balance.\" (wallet), \"Shows a member's level card.\" (rank),
   \"Sends money to another member.\" (pay), \"Lists items in the
   economy shop.\" (market), \"Open the setup panel for admins; the
   member rank panel for regular members.\" (level). Her seferinde
   \"bu benim işime yarar mı\" diye yeniden düşünmek zorunda kaldım;
   özellikle `/level` satırı üye olarak korkuttu ve açmadım.
2. **Sonuç ekranı örnekleri hâlâ yok.** Kazanç mesajı (\"+150 coin
   kazandın\" gibi), bakiye tutarı, seviye kartı, ürün/fiyat listesi ve
   para gönderme onay adımı bu turda da yüzeyde örnek olarak yok.
   Yolları bulmama rağmen işi bitirdiğimi doğrulayamadım; kısmi
   puanların ana sebebi bu, iki turda da aynı.
3. **Tur hâlâ \"bitir\" demiyor.** Son kategoriden sonra kapanış
   mesajı yok; yalnızca \"▶️ Örnekle Dene\" ve \"↩️ Kategorilere Dön\"
   düğmeleri var. Turu bitirip bitirmediğimi anlayamıyorum.
4. **Köşeli parantezler belirsiz.** \"`/pay [kullanici] [miktar]`\"
   satırında iki alan da isteğe bağlı görünüyor; göndermede ikisi de
   zorunlu olmalı. Aynı belirsizlik `/rank [@üye]` satırında da var:
   parametreyi gördüm ama \"başkasına bakılır\" cümleyle yazmıyor.
5. **Aynı işe çok ad.** Dükkân için market/shop/store/pazar/econpanel;
   bakiye için wallet/balance/bal; gönderme için pay/give ile
   givemoney/ecogive/mint yan yana. Telefonda aklıma gelen ilk kelimeyi
   yazsam kapıyı bulamayabilirim.
6. **Bekleme hatası örneği başka komut için.** \"**⏳ Biraz bekleyin**
   Bu komutu tekrar kullanabilmek için ****37 saniye**** beklemelisiniz.
   Doğru kullanım için `f.help kick` yazabilirsiniz.\" Metin Türkçe
   ama `/daily` gibi bir komutu yeniden denediğimde aynı hatayı görüp
   göremeyeceğimi, 37 saniyenin günlük ödüle uygulanıp
   uygulanmayacağını metinden anlayamadım (V-1).
7. **\"XP\" hâlâ açıklanmıyor.** \"Konuşarak XP kazan, liderlik
   tablosunda yüksel.\" Yeni üye olarak XP'nin ne olduğunu metin
   söylemiyor; iki turda da burada duraksadım.

En çok işime yarayan şeyler yine aynılarıydı: turdaki \"Merak etme...
yalnızca sen görürsün\" rahatlatması, yanlış komut yazdığımda hata
mesajının beni `f.help`e yönlendirmesi (\"**❌ Komut bulunamadı**\nAradığınız
komut bulunamadı. Yazımınızı kontrol edip tekrar deneyin. Doğru kullanım
için `f.help` yazabilirsiniz.\" + \"❓ Yardım\" düğmesi) ve yardım
listelerinin Türkçe cümleleri. Ama bu turda ne yazık ki yeni bir şey
eklenmedi: yüzey aynı, takılmalarım da aynı.
