# P1 — Acemi Üye raporu

Ben P1'yim: sunucuya bugün katıldım, botu ilk kez görüyorum, her şeyi
telefondan yapıyorum. Bana "ne oldu, ilk adımım ne, kaybolmayayım" diye
anlatılması lazım.

**Nasıl baktım?** Yalnızca önümde açık olan ekran metinlerine
(`SURFACE-tr.md`) ve kendi görevlerime (`PERSONAS.md` P1 bölümü) bakarak,
gerçek bir kullanıcıyımış gibi adım adım yürüdüm. Botun içini görmedim,
Discord'u da gerçekten açmadım. Ekran metinlerinde olmayan bir sonucu
uydurmadım; göremediğim yerde "burada takıldım" diye yazdım ve tahminle
ilerlediğim yeri işaretledim. O yüzden birçok görev "kısmi" kaldı:
kapıyı buldum ama işin sonucunu gösteren ekran metni önümde yoktu.

Özet: **1 görev tamamlandı, 6 görev kısmi, 0 görev başarısız.**

---

## P1-1 Turu baştan sona tamamlama

**Başlangıç varsayımım:** Sunucuya yeni katılmışım, bana bir hoş geldin
mesajının geldiğini varsayıyorum.

**Adım adım:**

1. Önümde önce bir dil seçimi çıktı: "Önce dilini seç / Pick your
   language first:", altında "Türkçe / English / Geç/Skip" butonları ve
   "(Şimdilik geç — sonra /language ile değiştirebilirsin...)". Türkçe
   butonuna bastım.
2. Hoş geldin mesajında şöyle yazıyordu: "👇 **Bir kategori seç** — sana
   uygun komutları göstereyim. Sonra **Örnekle Dene** butonuyla güvenli
   bir örneğe bakabilirsin." ve "Merak etme: butonlara bastığında
   verdiğim yanıtları yalnızca sen görürsün, kanala bir şey yazılmaz."
   Bu beni rahatlattı, bastım.
3. Turun açılışında düğmeler şunlardı: "🔧 Genel / 🎮 Eğlence / 💰 Ekonomi /
   📈 Seviye / 🎫 Bilet / 🛡️ Moderasyon". Altında da "Daha ayrıntılı
   liste istersen `f.help` komutu da duruyor" yazıyordu.
4. Sırayla her kategoriye girdim. Örneğin 💰 Ekonomi adımında:
   "Sanal para kazan, bakiyeni gör. Gerçek para değil." ve listede
   "`/daily`: Günlük ödülünü al", "`/wallet`: Kendi bakiyeni gör",
   "`/work`: Çalışıp sanal para kazan" yazıyordu. Düğmeler: "▶️ Örnekle
   Dene" ve "↩️ Kategorilere Dön".
5. Her kategoride "Örnekle Dene"ye bastım, örneğe baktım (örneğin
   ekonomide "`/wallet`" örneği ve "Bakiye sorgusu yalnızca bilgi
   gösterir; para harcamaz" notu), sonra "Kategorilere Dön" ile geri
   döndüm. 6 kategoriyi de böyle gezdim.

**Sonuç: kısmi.** Ölçütüm şuydu: turu başlatan yüzeye uğramak, tüm
adımları sırayla geçmek ve tur sonunda gösterilen tamamlama/son
mesajını görmek. Başlatan yüzeye ulaştım ve 6 kategorinin hepsine
girdim; ama adımlar "sırayla" değil, seçmeli bir liste gibi duruyor ve
turun sonunda bir "tamamladın" mesajı görmedim.

**Takıldığım yer:** En son 🛡️ Moderasyon örneğine baktığımda önümde
yine yalnızca "▶️ Örnekle Dene" ve "↩️ Kategorilere Dön" düğmeleri
vardı. **Burada takıldım:** tur bitti mi, bitmedi mi anlayamadım, çünkü
metin hiçbir yerde "sonraki adım" ya da "turu bitir" demiyor ve son
kategoriden sonra bir kapanış mesajı yok. Bir de hoş geldin mesajını
kaçırsaydım turu nereden başlatacağımı yardım listesinde aramak
zorunda kalırdım; orada da tur, "Genel Araçlar" sayfasının ikinci
sayfasında ufak bir satır olarak duruyor:
"`f.[tur|yardim-panel|rehber|baslangic]`: Yeni üyeler için butonlu
hızlı yardım turunu açar."

**Daha iyi olsaydı beklediğim akış:** Her kategoriden sonra "Sonraki:
📈 Seviye ➡️" düğmesi ve son adımda "🎉 Turu bitirdin! Şimdi ilk
paranı kazanmak için /work yazmayı dene." gibi bir kapanış mesajı.

---

## P1-2 İlk parayı kazanma yolunu bulma

**Başlangıç varsayımım:** Hiç param yok, cüzdanım boş.

**Adım adım:**

1. Turdaki 💰 Ekonomi adımında bana kazanç yolları sıralandı:
   "`/daily`: Günlük ödülünü al", "`/work`: Çalışıp sanal para kazan".
2. Yardımda "💰 Gelişim ve Ekonomi" kategorisine girdim. Orada da
   "`f.daily`: Günlük ödülünüzü alır." ve "`f.work`: Çalışarak para
   kazanır." yazıyordu. Paramı kazanmak için ilk deneyeceğim şeyin
   `/work` (çalışmak) olduğuna karar verdim; `/daily` de ikinci adayım.
3. `/work` yazıp göndermeyi tahmin ettim (tahminimi işaretliyorum:
   hoş geldin mesajında "`/` yazıp komut adını seçmen yeterli" diyordu,
   o yüzden böyle yapacağımı düşündüm).

**Sonuç: kısmi.** Ölçütüm: para kazandıran bir eylemi bulmak, eylemi
tamamlamak ve bakiyemin arttığını görmek ya da kazanç mesajını okumak.
Kazandıran eylemi buldum; ama kazanç mesajını önümdeki metinlerde
göremedim — `/work` ve `/daily` için yalnızca adları ve tek cümlelik
açıklamaları var, çalıştırdıktan sonra ne yazacağını gösteren bir
örnek yok. O yüzden "param arttı" diyemiyorum, uydurmadım.

**Takıldığım yerler:**

- Aynı listede "`f.gamble`: Yazı tura ile bahis oynar" de vardı;
  param yokken yazı tura mı, çalışmak mı diye bir an duraksadım.
- "`f.earn`: Küçük işler ve toplama ile coin kazanma komutları" satırını
  açınca balık/avcılık/madencilik gibi alt yollar gördüm ve bunların
  para mı eşya mı kazandırdığını karıştırdım. Açıklamalarında
  "envantere ürün ekler" yazıyordu, yani bunlar doğrudan para değil
  gibi geldi.
- Komutların tek tek anlatıldığı sayfalara girince cümleler İngilizceye
  döndü: `/daily` için "Claims your daily reward.", `/work` için
  "Earns money by working." yazıyordu. Yeni üye olarak Türkçe listeden
  bulmuştum, ama detaya inince dilin değişmesi beni yavaşlattı.

**Daha iyi olsaydı beklediğim metin:** `/work`'ü çalıştırınca
"🛠️ Çalıştın! +150 coin kazandın. Bakiyen: 150" gibi bir mesaj ve
altında "💰 Bakiyemi Gör" düğmesi beklerdim.

---

## P1-3 Bakiyeyi görme

**Başlangıç varsayımım:** P1-2'de az da olsa para kazandığımı
varsayıyorum ama tutarı bilmiyorum.

**Adım adım:**

1. Turdaki 💰 Ekonomi adımında "`/wallet`: Kendi bakiyeni gör
   (başkasınınkine de bakabilirsin)" yazıyordu.
2. Yardımda da "`f.[wallet|balance|bal]`: Cüzdan ve banka bakiyesini
   gösterir." satırını gördüm.
3. `/wallet` yazıp göndermeyi seçtim; paranoyak olmadan, yalnızca
   bilgi gösterecek bir sorgu olduğunu turdaki örnekten biliyordum:
   "Bakiye sorgusu yalnızca bilgi gösterir; para harcamaz."

**Sonuç: kısmi.** Ölçütüm: bakiye yüzeyine ulaşıp ekrandaki tutarı
doğru okuyup söyleyebilmek. Yüzeye giden yolu buldum (üç ayrı yerden:
tur, yardım listesi, ekonomi panelindeki "💰 Bakiye" düğmesi) ama
bakiye ekranının kendisini — yani tutarın yazılı olduğu örneği —
önümdeki metinlerde göremedim. Tutarı söyleyemem, uydurmadım.

**Takıldığım yer:** `/wallet`'ın tek tek anlatıldığı sayfada açıklama
İngilizceydi: "Shows wallet and bank balance." Altında ayrıca
"cooldowns / deposit / withdraw / profile" gibi alt komutlar
sıralanıyordu; hangisinin "bakiyemi göster" olduğunu telefonda
düşünmek zorunda kaldım. Bir de turdaki "`/profile`: Ekonomi profilin
ve istatistiklerin" satırı yüzünden bakiyenin profilde mi cüzdanda mı
olduğunu karıştırdım.

**Daha iyi olsaydı beklediğim metin:** Bakiye ekranında açıkça
"Cüzdanın: 150 coin · Bankan: 0 coin" yazması ve o sayfanın başlığının
Türkçe olması.

---

## P1-4 Seviyeyi görme

**Başlangıç varsayımım:** Sunucuda biraz sohbet etmişim, seviyemi
merak ediyorum.

**Adım adım:**

1. Turdaki 📈 Seviye adımında: "`/rank`: Kendi seviye kartın ve XP
   durumun.", "`/level`: Butonlu rank paneli; kendi kartını düzenle."
   yazıyordu. "Kendi seviye kartın" dediği için `/rank`'i seçtim.
2. Yardımda "`f.rank`: Shows a member's level card." satırını da
   gördüm.
3. `/level`'i açmayı ilk bakışta istemedim, çünkü yardımda o satır
   şöyle başlıyordu: "Open the setup panel for admins; the member rank
   panel for regular members." — yani İngilizce ve "yetki/sahip"
   kokan bir açıklama. Üye olarak korkup `/rank`'e yöneldim.

**Sonuç: kısmi.** Ölçütüm: kendi profil/seviye yüzeyine ulaşıp
seviyemi ve (varsa) bir sonraki seviyeye kalanını okumak. Yüzeye
giden yolu buldum ama seviye kartının örneğini, yani "Seviye: 3,
sonraki seviyeye 40 XP" gibi bir metni önümde göremedim.

**Takıldığım yer:** Turdaki "Konuşarak XP kazan, liderlik tablosunda
yüksel" cümlesindeki "XP" kısaltmasını ilk kez görüyordum; ne demek
olduğunu metin açıklamıyor. Ayrıca seviye bilgisini para ekranında
arayıp aramadığımı kendime sordum — bakiye ile seviyenin aynı panelde
olup olmadığını metinlerden anlayamadım.

**Daha iyi olsaydı beklediğim metin:** Seviye kartında "⭐ Seviyen: 3 ·
Sonraki seviyeye: 40 XP kaldı" gibi açık bir satır ve XP'nin yanında
kısa bir açıklama: "XP, sohbet ettikçe kazandığın puan demektir."

---

## P1-5 Arkadaşıma para gönderme

**Başlangıç varsayımım:** P1-2 ve P1-3'teki gibi, az param olduğunu
ve arkadaşımın adını bildiğimi varsayıyorum.

**Adım adım:**

1. Yardımda "💰 Gelişim ve Ekonomi" sayfasında
   "`f.[pay|give]`: Başka bir üyeye para gönderir." satırını gördüm.
2. Komutun anlatıldığı sayfada eğik çizgi hâli şöyle yazıyordu:
   "`/pay [kullanici] [miktar]`". Buradan, önce kullanıcıyı sonra
   tutarı yazacağımı tahmin ettim (tahminimi işaretliyorum: metin
   sırayı cümleyle söylemiyor, yalnızca köşeli parantezli iki alan
   yan yana duruyor).
3. Arkadaşımı seçip tutar olarak 10 yazmayı denedim.

**Sonuç: kısmi.** Ölçütüm: gönderme yüzeyine ulaşıp alıcı ve tutar
alanlarını doldurmak ve onay adımına varmak. Komuta ve iki alana
ulaştım; ama onay adımını önümdeki metinlerde göremedim. Gönderme
ekranında bir "Onayla" düğmesi olup olmadığını metinlerden
anlayamadım — "Onayla" sözcüğünü yalnızca form girişlerinde gördüm.

**Takıldığım yerler:**

- "`/pay [kullanici] [miktar]`" satırındaki köşeli parantezler bana
  "ikisi de isteğe bağlı" gibi geldi; para gönderirken ikisi de
  zorunlu olmalıydı, metin bunu söylemiyor.
- Komutun tek cümlelik açıklaması İngilizceydi: "Sends money to
  another member." Yardım listesindeki Türkçe satırdan bulmuştum ama
  detaya girince tekrar duraksadım.
- Aynı yardım listesinde yönetim sayfasında
  "`f.[givemoney|ecogive|mint]`" gibi bir satır da vardı ("Bir
  kullanıcıya ekonomi bakiyesi ekler"). "give" ile "givemoney"
  birleşince hangisinin arkadaşım için doğru olduğunu karıştırmak
  kolaydı; doğru olanın `/pay` olduğuna yardım listesindeki
  "Başka bir üyeye para gönderir" cümlesinden vardım.

**Daha iyi olsaydı beklediğim akış:** "/pay yazınca önce arkadaşını
seç, sonra tutarı yaz" diye yol gösteren bir ekran ve sonunda
"@arkadaşına 10 coin gönderilsin mi? [Gönder] [Vazgeç]" gibi açık bir
onay adımı beklerdim.

---

## P1-6 Yardım/komut listesini bulma

**Başlangıç varsayımım:** Bir şeyi yapamamışım, botun içinde yardım
aramak istiyorum; ilk aklıma gelip kanala düz yazı yazmak da olabilir.

**Adım adım:**

1. Önce kanala düz yazı yazmayı düşündüm; ama yanlış bir şey yazarsam
   ne olacağını gösteren bir örnek metin vardı: "**❌ Komut
   bulunamadı** Aradığınız komut bulunamadı. Yazımınızı kontrol edip
   tekrar deneyin. Doğru kullanım için `f.help` yazabilirsiniz."
   Altında bir de "❓ Yardım" düğmesi vardı. Bu beni `/help` yazmaya
   yönlendirdi.
2. `/help` yazdım (tahminimi işaretliyorum: turdaki hoş geldin
   mesajında "`/` yazıp komut adını seçmen yeterli" ve turun
   açılışında "Daha ayrıntılı liste istersen `f.help` komutu da
   duruyor" yazıyordu).
3. Yardım paneli açıldı. Başlığı İngilizceydi: "❓ Interactive Help
   Center ❓" ve altında "Welcome! Use the selection box menu below
   to seamlessly flip through available toolsets and modules."
   Hemen altında "`f.help [command]`" kısayolu ve Türkçe kategori
   listesi duruyordu: "⚙️ Yönetim ve Ayarlar", "🔨 Moderasyon",
   "💰 Gelişim ve Ekonomi" gibi.
4. "💰 Gelişim ve Ekonomi" kategorisini açtım ve içindekileri
   gördüm: günlük ödül, işler, bakiye, dükkân, para gönderme gibi
   komutlar sayfa sayfa sıralanıyordu.

**Sonuç: tamamlandı.** Ölçütüm: yardım yüzeyine ulaşıp en az bir
kategori/komut listesini açmak ve içindekileri gördüğümü doğrulamak.
Kategoriyi açtım ve listeyi gördüm.

**Takıldığım yer:** Yardımın ilk ekranı İngilizce başlıyor;
telefonun küçük ekranında "selection box menu"nün ne anlama geldiğini
hemen anlayamadım. Kategori satırlarında da "16 commands in Gelişim ve
Ekonomi" gibi İngilizce sayaçlar vardı. Yanlış komut yazdığımda çıkan
hata mesajının ve turdaki ipucunun beni doğru kapıya (`f.help`)
götürmesi olmasaydı, yardımın nereden açılacağını ilk bakışta
bulamayabilirdim.

**Daha iyi olsaydı beklediğim metin:** Yardımın başında
"❓ Yardım Merkezi — bir kategori seç, komutlara bak." gibi Türkçe bir
başlık ve altında "Bilmediğin komutu sormak için: /help komut-adi"
cümlesi beklerdim.

---

## P1-7 Dükkânı bulma

**Başlangıç varsayımım:** Param olunca bir şey satın alıp
alamayacağımı merak ediyorum; satın alma şart değil, dükkânı bulmak
istiyorum.

**Adım adım:**

1. Yardımda "💰 Gelişim ve Ekonomi" sayfasında
   "`f.[market|shop|store]`: Ekonomi mağazasındaki eşyaları
   listeler." satırını gördüm.
2. Telefonda `/market` yazıp göndermeyi seçtim. Komutun sayfasında
   eğik çizgi hâli "`/market`" diye yazıyordu ve altında
   "`market buy`: Mağazadan bir eşya satın alır" alt komutu vardı.
3. Alternatif olarak aynı sayfada "`f.[econpanel|marketpanel|pazar]`:
   Butonlu ekonomi panelini açar (eşya al/sat)" satırını da gördüm.
   Ekonomi panelinin giriş metni Türkçeydi ve hoşuma gitti: "Eşya
   almak için **Satın Al**, satmak için **Eşya Sat** butonuna basın;
   eşya seçimi, adedi ve onay adımı panelden yapılır." Düğmeler:
   "🛒 Satın Al / 🪙 Eşya Sat / 💰 Bakiye / 🎒 Envanter".
4. İki kapıdan `/market`'i seçtim çünkü telefonda `/` ile yazmaya
   alışmıştım; panelin komutu yalnızca eski yazı yoluyla açılıyor
   gibi yazıyordu ("Prefix-only: no new hybrid node is added because
   of the 100 global slash limit.") — bu cümleyi yeni üye olarak
   anlayamadım ama "/ ile yok" izlenimini verdi.

**Sonuç: kısmi.** Ölçütüm: dükkân/mağaza yüzeyine ulaşıp ürün
listesini gördüğümü söylemek. Dükkâna giden kapıları buldum; ama
ürünlerin ve fiyatların listelendiği bir ekran metni önümde yoktu,
o yüzden ürün gördüm diyemiyorum.

**Takıldığım yer:** Aynı yere giden çok kapı vardı: market, shop,
store, econpanel, marketpanel, pazar. Hangisini yazacağımı yardım
listesinden çözdüm ama telefonda ilk aklıma gelen kelimeyi yazsam
bulamayabilirdim. Bir de ürün listesi örneği olmayınca "dükkânda ne
satılıyor, kaça satılıyor" sorum cevapsız kaldı.

**Daha iyi olsaydı beklediğim metin:** Dükkân ekranında
"🛒 Dükkân — Parayla şunlar alınır: ..." başlıklı, ürünleri ve
fiyatları yazan bir liste ve altında "Satın almak için bir ürüne
dokun." cümlesi beklerdim.

---

## Bütün görevlerde tekrar eden takılmalarım

1. **Detaya inince dil değişiyor.** Kategori listeleri Türkçe ama
   komutların tek tek anlatıldığı sayfalar çoğunlukla İngilizce
   cümlelerle başlıyor ("Claims your daily reward.", "Shows wallet
   and bank balance.", "Sends money to another member.", "Lists
   items in the economy shop."). Bir yeni üye olarak her seferinde
   "bu benim işime yarar mı" diye yeniden düşünmek zorunda kaldım.
2. **Sonuç ekranı örnekleri yok.** Kazanç mesajı, bakiye tutarı,
   seviye kartı, ürün listesi ve gönderme onay adımı önümdeki
   metinlerde örnek olarak gösterilmiyor. Yolları bulmama rağmen
   işi gerçekten bitirdiğimi doğrulayamadım; bu yüzden yukarıdaki
   görevlerin çoğu "kısmi" kaldı.
3. **Aynı işe çok ad.** Dükkân için market/shop/store/pazar/
   econpanel; bakiye için wallet/balance/bal. Telefonda aklıma gelen
   ilk kelimeyi yazsam kapıyı bulamayabilirim.
4. **Bazı düğme/cümlelerin ne yaptığını ilk bakışta anlayamadım:**
   turda "sonraki/bitir" olmaması, yardım başlığının İngilizce
   olması, "XP" kısaltmasının açıklanmaması ve "`/pay [kullanici]
   [miktar]`" satırındaki köşeli parantezlerin ne demek olduğu.

En çok işime yarayan şeyler: turun başında "Merak etme...
yalnızca sen görürsün" diye rahatlatması, yanlış komut yazdığımda
hata mesajının beni `f.help`e yönlendirmesi ve yardım listelerinin
Türkçe cümlelerle ne işe yaradıklarını söylemesi.
