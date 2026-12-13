# P1 — Acemi Üye persona raporu, Tur 2 (fix sonrası yeniden koşu)

Ben P1'yim: sunucuya bugün katıldım, botu ilk kez görüyorum, her şeyi
telefondan yapıyorum.

**Bu koşu hakkında:** Bu rapor, fix'ler ve snapshot v2 `main`'e girdikten
sonra `git merge main` ile güncellenmiş yüzeyden yeniden koşuldu
(merge commit `faa7f9b`). Kaynak koduna bakmadım; yalnız izinli yüzey
metinlerine (`SURFACE-tr.md`), PERSONAS.md'deki P1 görevlerime, kendi
Tur 1 raporuma ve RUBRIC'e baktım. Aynı gün fix'lerden ÖNCE koşulmuş bir
erken Tur 2 raporu vardı (o anki main `0e3834e`, SURFACE Tur 1'den beri
değişmemişti); bu rapor onu geçersiz sayar ve onun yerine geçer —
karşılaştırmada "erken R2" diye ayrıca işaretledim.

Özet: **Tekrar koşulan 6 görevden 1'i tamamlandı, 5'i kısmi, 0'ı
başarısız.** (P1-6 Tur 1'de tamamlanmıştı, tekrar koşulmadı.)
Tur 1'e göre toplam: 7 görevde 9/14 puan (Tur 1: 8/14).

---

## P1-1 Turu baştan sona tamamlama

**Adım adım:**

1. Dil kapısı: "Önce dilini seç / Pick your language first:" — Türkçe'ye bastım.
2. Karşılama: "👇 **Bir kategori seç** — sana uygun komutları göstereyim. Sonra
   **Örnekle Dene** butonuyla güvenli bir örneğe bakabilirsin." ve
   "🔒 Merak etme: butonlara bastığında verdiğim yanıtları **yalnızca sen**
   görürsün, kanala bir şey yazılmaz."
3. 🔧 Genel adımı: "Botun durumu ve kendi profilin hakkında güvenli bilgiler."
   Düğmeler: "▶️ Örnekle Dene / ➡️ Sonraki / ↩️ Kategorilere Dön".
4. "➡️ Sonraki" ile sırayla 🎮 Eğlence → 💰 Ekonomi → 📈 Seviye → 🎫 Bilet
   adımlarına geçtim. Her adımda bir sonraki düğmesi vardı.
5. Son adım 🛡️ Moderasyon: "Yalnızca yetkili üyeler kullanır; yetkin yoksa bot
   sana 'yetkin yok' der, korkma." Düğmeler: "▶️ Örnekle Dene /
   🎉 Turu Bitir / ↩️ Kategorilere Dön". "🎉 Turu Bitir"e bastım.

**Sonuç: Kısmi (1).** Adımlar: 8 (optimal: 8) — dil seçimi 1, kategori seçimi 1,
Sonraki 5, Turu Bitir 1. Yanlış yol: 0.
**Tur 1'den farkı:** Tur 1'de ne "Sonraki" vardı ne bitirme düğmesi; tur
seçmeli bir liste gibi duruyordu. Artık zincir açık ve son adımda bitirme
düğmesi var.

**Takıldığım yer:** "🎉 Turu Bitir"e basınca önümde bir tamamlama/son mesajı
yok — yüzeyde bitirme düğmesinin adı dışında tur sonu metni geçmiyor
(aradım: "Turu bitirdin/tamamladın" türü bir kapanış satırı yok). Yani turu
bitirdiğimi düğmeden anlıyorum ama "bitti, şimdi ne yapayım" diyen bir
kapanış mesajı görmedim. Kriterin "tur sonunda görüntülenen tamamlama/son
mesajını gördü" parçası bu yüzden eksik.
0 bilgiyle: Evet.

---

## P1-2 İlk parayı kazanma yolunu bulma

**Adım adım:**

1. Tur 💰 Ekonomi adımında: "`/daily`: Günlük ödülünü al." ve
   "`/work`: Çalışıp sanal para kazan."
2. Detayına baktım: "`f.work` … Çalışarak para kazanır." ve altında örnek
   sonuç: "**💼 Çalışma tamamlandı** — Mesainizden **+120** coin kazandınız."
   Artık detay sayfası Türkçe; Tur 1'de "Earns money by working." yazıyordu.
3. `/work` yazıp göndermeyi seçtim (gerekçe: kazanç mesajı örnekte açıkça
   yazıyor).

**Sonuç: Tamamlandı (2).** Adımlar: 2 (optimal: 2). Yanlış yol: 0.
Takılma: yok. Kanıt: "**+120** coin kazandınız." ve "Çalışarak para kazanır."
Kriterin "kazanç mesajını okuma" kolu örnek sonuçla karşılanıyor.
0 bilgiyle: Evet.

**Küçük not:** Aynı listede "`f.gamble`: Yazı tura ile bahis oynar." hâlâ
duruyor ama bu turda param yokken ona yönelemedim; `/daily` ve `/work`
açıklamalarıyla kazanç yolu olarak kendilerini net ayırıyor.

---

## P1-3 Bakiyeyi görme

**Adım adım:**

1. Turda: "`/wallet`: Kendi bakiyeni gör (başkasınınkine de bakabilirsin)."
2. Detay sayfası artık Türkçe: "Cüzdan ve banka bakiyesini gösterir." ve örnek
   sonuç: "**💰 Cüzdan** — Bakiye: **1.250** coin".
3. `/wallet` yazıp göndermeyi seçtim; turdaki not hâlâ yardımcıydı:
   "Bakiye sorgusu yalnızca bilgi gösterir; para harcamaz."

**Sonuç: Kısmi (1).** Adımlar: 2 (optimal: 2). Yanlış yol: 0.
**İyileşme:** Örnek sonuç ve Türkçe detay geldi; tutarı ekrandan okuyabiliyorum.
**Takıldığım yer:** Açıklama "Cüzdan **ve banka** bakiyesini" diyor ama örnek
sonuçta tek satır var: "Bakiye: **1.250** coin" — banka tutarını göremedim.
Bir de alt komutların örnek sonuçları aynı satırı tekrarlıyor: `wallet
cooldowns` ve `wallet deposit` sayfalarında da örnek sonuç yine
"Bakiye: **1.250** coin" yazıyor; hangisinin gerçek bakiye ekranı olduğunu
telefonda ayırt etmekte duraksadım.
0 bilgiyle: Kısmen — cüzdan/banka ayrımı örnekte yok.

---

## P1-4 Seviyeyi görme

**Adım adım:**

1. Tur 📈 Seviye adımında: "`/rank`: Kendi seviye kartın ve XP durumun."
   XP artık açıklanıyor: "XP, sohbet ettikçe biriken puandır; seviye atlamak
   için XP toplarsın." (Tur 1'de bu cümle yoktu.)
2. Detay sayfası Türkçe: "Bir üyenin seviye kartını gösterir." Örnek sonuç:
   "**⭐ Seviye kartı** — alex — Seviye 4, XP 320/500".

**Sonuç: Kısmi (1).** Adımlar: 2 (optimal: 2). Yanlış yol: 0.
**İyileşme:** XP açıklaması ve örnek seviye kartı geldi; seviye okunabiliyor.
**Takıldığım yer:** Kriter "bir sonraki seviyeye kalanı" da istiyor. Kart
"XP 320/500" diyor ama kalan tutarı (500 − 320 = 180) benim hesaplamam
gerekiyor; ekranda "sonraki seviyeye 180 XP kaldı" diye yazanı göremedim.
0 bilgiyle: Kısmen — kalan, ekranda yazmıyor.

---

## P1-5 Arkadaşıma para gönderme

**Adım adım:**

1. Yardımda: "`f.[pay|give]`: Başka bir üyeye para gönderir."
2. Detay sayfası artık Türkçe: "Başka bir üyeye para gönderir."
   Sözdizimi yine: "`/pay [kullanici] [miktar]`". Örnek sonuç:
   "**💸 Ödeme gönderildi** — Belirtilen miktar karşı tarafa aktarıldı."
3. Alıcı ve tutar alanlarını doldurduğumu varsaydım (12 coin yazmayı denedim).

**Sonuç: Kısmi (1).** Adımlar: 3 (optimal: 2) — başvuru bulma, doldurma,
sonucu doğrulama. Yanlış yol: 0.
**İyileşme:** Detay Türkçe ve gönderme sonrası örnek sonuç var.
**Takıldığım yer:** Kriterin ölçtüğü şey onay adımına varmak; ama yüzeyde
/pay için bir onay ekranı/düğmesi örneği göremedim — örnek sonuç doğrudan
"Ödeme gönderildi" diyor, onay adımını atlıyor. Ayrıca "`/pay [kullanici]
[miktar]`" satırındaki köşeli parantezler iki alanın da isteğe bağlı olduğu
izlenimini Tur 1'deki gibi vermeye devam ediyor; metin sırayı cümleyle
söylemiyor.
0 bilgiyle: Kısmen — onay adımı ve alan zorunluluğu yüzeyde yok.

---

## P1-7 Dükkânı bulma

**Adım adım:**

1. Yardımda: "`f.[market|shop|store]`: Ekonomi mağazasındaki eşyaları listeler."
2. Detay sayfası Türkçe ve örnek sonucu var: "**🛒 Market** — Eşya listesi
   gösterildi; satın almak için paneli kullanın."
3. Panel kapısı da önümde: "**ℹ️ Ekonomi Paneli** — Eşya almak için **Satın Al**,
   satmak için **Eşya Sat** butonuna basın…" Düğmeler: "🛒 Satın Al / 🪙 Eşya
   Sat / 💰 Bakiye / 🎒 Envanter".

**Sonuç: Kısmi (1).** Adımlar: 2 (optimal: 2). Yanlış yol: 0.
**İyileşme:** Market'in örnek sonucu ve panel girişi var; kapılar net.
**Takıldığım yer:** Örnek sonuç "Eşya listesi gösterildi" diyor ama listenin
kendisini — ürün adları ve fiyatları — göremedim; panel girişinde de ürün
örneği yok. Kriter "ürün listesini gördüğünü söyledi" diyor; ben kapıyı ve
"liste gösterildi" cümlesini gördüm, listeyi değil.
0 bilgiyle: Kısmen — ürün/fiyat örneği yüzeyde yok.

---

## Varyasyon 1 (P1-2 varyasyonu): Aynı gün ikinci kez günlük ödül

**Durum:** `/daily`'yi az önce aldım, tekrar basmayı deniyorum.
**Adım adım:**

1. `/daily` yazdım. Önümde bekleme hatası: "**⏳ Biraz bekleyin** — Bu komutu
   tekrar kullanabilmek için ****37 saniye**** beklemelisiniz." ve altında
   "Doğru kullanım için `f.help daily` yazabilirsiniz." ile "❓ Yardım" düğmesi.

**Sonuç: Kısmi (1).** Adımlar: 1 (optimal: 1). Yanlış yol: 0.
**Takıldığım yer:** İki metin çelişiyor gibi geldi: `/daily` örnek sonucu
"- **+500** coin hesabınıza eklendi. **Yarın tekrar gelin!**" diyor, bekleme
hatası "37 saniye" diyor. Telefonda "yarın mı, 37 saniye sonra mı?" diye
duraksadım; ayrıca hatada "37 saniye sonra tekrar dene" dışında bir alternatif
(ör. o sırada /work ile kazan) önerilmiyor. Metindeki "****37 saniye****"
kalın işaretleri de ham görünüyor.
0 bilgiyle: Evet (hata metni Türkçe ve açık).

**Not:** Erken R2'de bekleme örneği `kick` içindi ("f.help kick"); güncel
yüzeyde örnek `daily` için çeşitlendirilmiş — bu kısım düzelmiş.

---

## Varyasyon 2 (P1-4 varyasyonu): Arkadaşımın seviyesine bakma

**Durum:** Arkadaşımın seviyesini merak ediyorum, kendiminkini değil.
**Adım adım:**

1. `/rank` detayında sözdizimi: "`/rank [member]`" — üyeyi seçebileceğimi
   buradan anladım ve arkadaşıma bakmayı seçtim.
2. Örnek sonuç yine: "alex — Seviye 4, XP 320/500".

**Sonuç: Kısmi (1).** Adımlar: 2 (optimal: 2). Yanlış yol: 0.
**Takıldığım yer:** Örnek kart hep aynı kişiyi ("alex") gösteriyor; arkadaşım
adıyla bir örnek, yani "[member] alanına arkadaşı yazınca onun kartının
geldiğini" gösteren bir metin görmedim. Yolu sözdiziminden çıkardım ama
sonucu örnekten doğrulayamadım.
0 bilgiyle: Kısmen — hedef üye parametresinin örneği yok.

---

## Karşılaştırma tablosu

| Görev | Tur 1 | Erken R2 (fix öncesi) | Tur 2 (bu koşu) | Ne değişti |
|---|---|---|---|---|
| P1-1 Tur | 1 Kısmi | 1 Kısmi | 1 Kısmi | "➡️ Sonraki" zinciri + "🎉 Turu Bitir" düğmesi geldi; kapanış mesajı hâlâ yok |
| P1-2 İlk para | 1 Kısmi | 1 Kısmi | **2 Tamamlandı** | `/work` örnek sonucu ("+120 coin kazandınız") + detay Türkçe |
| P1-3 Bakiye | 1 Kısmi | 1 Kısmi | 1 Kısmi | Örnek sonuç ("Bakiye: 1.250 coin") + detay Türkçe; banka tutarı örnekte hâlâ yok |
| P1-4 Seviye | 1 Kısmi | 1 Kısmi | 1 Kısmi | XP açıklaması + örnek kart ("Seviye 4, XP 320/500"); kalan XP açıkça yazmıyor |
| P1-5 Gönderme | 1 Kısmi | 1 Kısmi | 1 Kısmi | Detay Türkçe + örnek sonuç ("Ödeme gönderildi"); onay adımı örneği hâlâ yok |
| P1-6 Yardım | 2 Tamamlandı | — (tekrar koşulmadı) | — (tekrar koşulmadı) | Açılış artık Türkçe ("❓ Etkileşimli Yardım Merkezi") |
| P1-7 Dükkân | 1 Kısmi | 1 Kısmi | 1 Kısmi | Örnek sonuç ("Eşya listesi gösterildi") + panel girişi; ürün/fiyat listesi hâlâ yok |
| V-1 daily-cooldown | — | 1 Kısmi | 1 Kısmi | Bekleme hatası `daily` örneğiyle geldi ("37 saniye", "f.help daily"); "yarın gelin" ile çelişki + ham **** işareti sürüyor |
| V-2 arkadaş seviyesi | — | 1 Kısmi | 1 Kısmi | Sözdizimi `/rank [member]` var; örnek hep aynı isimde |

Puan toplamı (7 görev): Tur 1: 8/14 → Tur 2: **9/14** (oran 0,64).
Tekrar koşulan 6 görev: 5/12 → 7/12.

---

## Kalan takılma noktaları (alıntılı özet)

1. **Tur kapanışı yok (P1-1):** Son adımda "🎉 Turu Bitir" düğmesi var ama
   basınca görülecek tamamlama mesajı yüzeyde yok. Tur 1'deki ana takılma
   ("sonraki/bitir yok") giderildi; geriye yalnız kapanış metni eksikliği kaldı.
2. **Bakiye örneği tek satır (P1-3):** Açıklama "Cüzdan ve banka bakiyesini
   gösterir." derken örnek sonuç yalnız "Bakiye: **1.250** coin" diyor; alt
   komut örnekleri de aynı satırı kopyalıyor.
3. **Kalan XP yazmıyor (P1-4 / V-2):** "XP 320/500" var, "kalan" yok; arkadaş
   örneği de hep "alex".
4. **Onay adımı görünmüyor (P1-5):** Örnek sonuç gönderme sonrasını gösteriyor;
   onay ekranı ve alan zorunlulukları yüzeyde yok.
5. **Ürün listesi yok (P1-7):** "Eşya listesi gösterildi; satın almak için
   paneli kullanın." cümlesi var, ürün adı/fiyatı yok.
6. **Cooldown çelişkisi (V-1):** "Yarın tekrar gelin!" ile "37 saniye
   beklemelisiniz." aynı gün içinde çelişkili okunuyor; "****37 saniye****"
   ham markdown olarak görünüyor.

**Genel:** Tur 2 fix'leri (snapshot sonuç örnekleri, Türkçe detay sayfaları,
tur Sonraki zinciri) tekrar koşulan görevlerin hepsinde ölçülebilir
ilerleme getirdi; yalnız P1-2 kriterin tamamını örnek sonuçla karşılıyor.
Kalan kısmi puanların ortak nedeni aynı: örnek sonuç var ama kriterin
ikincil parçası (kapanış mesajı, banka tutarı, kalan XP, onay adımı, ürün
listesi) yüzey metninde hâlâ yer almıyor.
