# P2 — Sunucu Sahibi simulasyonu raporu

Ben P2'yim: sunucuyu yeni kurdum, teknik biri değilim, masaüstünden bakıyorum.
Önümde yalnız botun kullanıcıya gösterdiği metinler vardı. Kaynak kod açmadım,
snapshot'ta görmediğim bir şeyi görmüş gibi yazmıyorum. Takıldığım yerde
tahmin ettiysem bunu açıkça işaretledim.

Genel başlangıç varsayımım (bütün görevler için): Bot sunucumda, ben sunucu
sahibi olarak ilk kez bakıyorum. Metinlerin başı bunu söylüyor:

> "Aşağıdaki sayfalar sunucu kurucusu gözünden render edildi; komut listesinde
> herkesin görebileceği tüm komutlar yer alır."

## P2-1 Sunucumu botla kurma

- **Başlangıç durumu varsayımı:** Bot sunucuda var, kurulumu hiç yapmadım.
- **Adım adım izim:**
  1. Yardım menüsüne baktım. Başlık "**❓ Interactive Help Center ❓**" ve
     altında "*Welcome! Use the selection box menu below to seamlessly flip
     through available toolsets and modules.*" yazıyor. Türkçeyi seçtiğimi
     sanıyordum ama ilk ekran İngilizceydi; yine de menüden
     "⚙️ Yönetim ve Ayarlar — 19 commands in Yönetim ve Ayarlar" satırını
     seçtim çünkü kurulumun ayarla ilgili olduğunu düşündüm.
  2. Sayfa 3'te şunu gördüm: "`f.setup`: Sunucu kurulum ve yonetim panelini
     acar." Bunu seçtim. Komut sayfasında da "**Usage:** `{prefix}setup` •
     `/setup`" yazıyor.
  3. Panel girişine geldim: "**⚙️ Kumiho Sistem Kurulum Menüsü**" ve
     "*Lütfen aşağıdaki menüden yapılandırmak istediğiniz sistemi seçin.*"
     Menüde "🛠️ Bir Sistem Seçin..." altında on sistem var: Log, Ticket,
     Özel Ses Odaları, Seviye, Başvuru, Öneri, Otomoderasyon, Forum, Çekiliş,
     Dil.
- **Takıldığım yer:** Burada takıldım, çünkü metin "*yapılandırmak istediğiniz
  sistemi seçin*" diyor ama bana hangi sırayla, kaç adımda ilerleyeceğimi,
  kaçıncı adımda olduğumu ve sonunda "*kurulum bitti*" diyen bir mesajı hiç
  göstermiyor. Önümdeki metinlerde alt paneller, "ileri/bitir" gibi adımlar
  ve kapanış mesajı yok. Tahminim şu oldu: her sistemi tek tek gezeceğim.
  Ama "hepsini bitirdim, sunucum kurulu" diyebileceğim bir son ekranı
  göremedim.
- **Sonuç: Kısmi.** Ölçüt (P2-1 başarı kriteri): "Kurulumu başlatan yüzeye
  ulaştı, akıştaki soru/adımları cevapladı ve kurulumun bittiğini söyleyen
  kapanış mesajını gördü." Başlatan yüzeye ulaştım; adımları cevaplayıp
  kapanışı gördüğümü metinden söyleyemem.
- **İstediğim iyileştirme:** Kurulum ana menüsünde istenen akış:
  "**⚙️ Sunucu Kurulumu — Adım 1/3: Önce kayıtların gideceği kanalı seçin.**
  [Kanal seç] [Sonraki adım] ... **✅ Kurulum tamamlandı.** Log kanalı:
  #mod-log · Karşılama: açık · Sonra değiştirmek istersen **/setup** ile
  bu menüye geri dönebilirsin."

## P2-2 Kimin girip çıktığını ve silinen mesajları görmek için günlük kanalı

- **Başlangıç durumu varsayımı:** Kurulum ana menüsündeyim; günlük kanalı
  hiç ayarlanmamış.
- **Adım adım izim:**
  1. Kurulum menüsünde "📝 Log Sistemi — Log kanalları ve şalter ayarları"
     satırını gördüm; bunu seçtim. Yardım listesinde de aynı işi anlatan
     satır vardı: "`f.log`: Log sistemi kurulum panelini açar."
  2. Komut sayfasına bakınca iki farklı anlatım gördüm. Biri İngilizce:
     "*Safely performs the log operation. Usage: `f.log`*". Altında alt
     seçeneklerin çoğu "*No description.*" yazıyor. **Tahminle ilerledim:**
     açıklamasız satırların arasında açıklanan tek satırı seçtim:
     "`log set` - Sets the channel for a log type. Usage:
     `{prefix}log set <type> <#channel>` (types: mesaj, ses, uyari, ticket,
     mod, basvuru, davet, sunucu, rol)".
  3. Görevim "kimin girip çıktığı ve mesaj silinirse ne olduğu" olduğu için
     hangi türü seçeceğimi metinden eşleştirmeye çalıştım: mesaj silme için
     "mesaj", girip çıkma için "sunucu" mu "davet" mi, emin olamadım.
- **Takıldığım yerler:**
  - Burada takıldım: "*Safely performs the log operation*" ne demek,
    buradan anlayamadım; üstelik seçeneklerin çoğu "*No description.*" diyor.
  - Burada takıldım: "*types: mesaj, ses, uyari, ticket, mod, basvuru, davet,
    sunucu, rol*" listesinde "kim girdi çıktı" için hangi kelimeyi
    yazacağım belli değil. İstenen davranış için her türün sade karşılığını
    ("sunucuya giriş/çıkış", "silinen mesajlar") beklerdim.
  - Burada takıldım: Bilet panelinde "*Kategori, yetkili rolleri ve log
    kanalı **Web Dashboard** üzerinden yapılandırılır.*" yazıyor. Yani log
    için bir yerde bu panel, bir yerde web tarafı mı, hangisine gideceğimi
    bilemedim.
  - Kanalı seçtikten sonra "kaydedildi" diyen bir onay metnini
    önümdeki metinlerde göremedim.
- **Sonuç: Kısmi.** Ölçüt (P2-2 başarı kriteri): "Log/günlük ayarının olduğu
  yüzeye ulaştı, bir kanal seçti ve ayarın kaydedildiğini gösteren onayı
  gördü." Yüzeye ve kanal seçme sözdizimine ulaştım; kaydedildi onayını
  alıntılayabilecek bir metin görmedim, o yüzden ölçütün son kısmı için
  "tamam" diyemem.
- **İstediğim iyileştirme:** Seçeneklerin sade adı ve sonucu şöyle olmalı:
  "**📝 Günlük kanalı — Sunucuya giriş/çıkışlar, silinen mesajlar ve
  moderasyon işlemleri buraya yazılır.** [Kanal seç: #mod-log] **✅ Kaydedildi.**
  Giriş/çıkış ve silinen mesaj kayıtları artık #mod-log kanalına gidecek."
  Tek kanalı her tür için ayrı ayrı yazmam gerekip gerekmediği de bu ekranda
  tek cümleyle yazılmalı.

## P2-3 Birisi kuralları bozarsa bot üzerinden nereden müdahale edeceğim

- **Başlangıç durumu varsayımı:** Kimseyi cezalandırmayacağım, sadece
  panelin yerini ve içindekileri öğrenmek istiyorum.
- **Adım adım izim:**
  1. Yardım menüsünden "🔨 Moderasyon — 27 commands in Moderasyon"
     kategorisini seçtim. Sayfa 2'de şunu gördüm: "`f.[modpanel|mod_panel]`:
     Butonlu moderatör kontrol panelini açar". Tur ekranında da "`f.modpanel`:
     Butonlu moderasyon paneli (yetki gerekir)." yazıyor. Panelin buradan
     açılacağını anladım.
  2. Panel girişine geldim: "**🛡️ Moderatör Kontrol Paneli**" ve "*Lütfen
     yapmak istediğiniz işlemi aşağıdaki butonlardan seçin. Yıkıcı işlemler
     onay aşamasından geçer.*" Butonlar: "👢 Kick", "🔨 Ban", "🧹 Softban",
     "⏱️ Mute/Unmute", "✅ Unban", "🧹 Purge", "☢️ Nuke", "🔒 Lock / Unlock",
     "⏳ Slowmode". Altında da "*Kumiho • /modpanel*" yazıyor.
- **Takıldığım yer:** Burada takıldım: Panel metninde "Üye İşlemleri: Kick •
  Ban • Softban • Mute/Unmute • Unban" sayılıyor; uyarma butonunu
  göremedim. Botun başka yerinde "`f.warn`: Bir üyeye uyarı verir ve
  veritabanına kaydeder" satırı var ama panelde uyarmanın olup olmadığını
  panel metninden anlayamadım. Görevim yalnızca yeri öğrenmek olduğu için
  ilerleyebildim.
- **Sonuç: Tamamlandı.** Ölçüt (P2-3 başarı kriteri): "Moderasyon panelinin
  girişine ulaştı ve panel açıldığında görünen eylem seçeneklerini
  (uyarma, susturma vb.) listelebildi." Panel girişine ulaştım ve buton
  listesini yukarıda tek tek yazabildim; susturmayı da gördüm. Uyarma
  butonunun panelde olmayışı ayrı bir eksiklik olarak kalıyor.
- **İstediğim iyileştirme:** Panelde üye işlemlerinin başına uyarma da
  konulmalı: "Üye İşlemleri: **⚠️ Uyar** • Kick • Ban • Softban • …" ve
  panelin en üstünde "*Kimi, neden cezalandırıyorsan burada seç; yıkıcı
  işlemler önce onayını ister.*" yazmalı.

## P2-4 Sunucuya yeni geleni karşılayan, kendim yazdığım mesaj

- **Başlangıç durumu varsayımı:** Sunucuma yeni gelen biri için kendi
  yazacağım bir karşılama metni istiyorum.
- **Adım adım izim:**
  1. Önce kurulum menüsüne baktım. Menüde Log, Ticket, Özel Ses Odaları,
     Seviye, Başvuru, Öneri, Otomoderasyon, Forum, Çekiliş ve Dil var;
     karşılama diye bir satır yok.
  2. Sonra yardım listelerinde "karşılama" aradım. Bulduğum tek şey botun
     kendi hazır mesajıydı: "**🎉 Example Community sunucusuna hoş geldin,
     alex!**" ve "*Ben **Kumiho** 🤖 Topluluğu yönetmek, eğlenmek ve seviye
     atlamak için buradayım.*" Bu, botun kendi tur mesajı; benim yazdığım
     metin değil.
  3. Bir yerde "*[iç ayrıntı gizlendi] — **Yeni üye karşılama olayları.**"*
     satırını gördüm ama satırın başında komut/panel adı yok; içinin
     gizlendiği yazıyor. **Tahminle ilerleyemedim**, çünkü hangi butona ya da
     komuta basacağım metinde yok.
- **Takıldığım yer:** Burada takıldım: Metin "*Yeni üye karşılama olayları*"
  diyor ama bunu nereden ayarlayacağımı, metni nereye yazacağımı ve hangi
  kanala gideceğini gösteren hiçbir satır yok. Hazır karşılama mesajını
  görünce "acaba ben de kanala böyle bir mesaj yazsam yeterli mi" diye
  düşündüm ama bunu doğrulayan bir metin göremedim.
- **Sonuç: Başarısız.** Ölçüt (P2-4 başarı kriteri): "Karşılama/hoş geldin
  ayarına ulaştı, bir metin yazdı ve kaydettiğini gösteren onayı gördü."
  Ayar yüzeyine ulaşamadım, metin yazma ve onay adımlarını hiç göremedim.
- **İstediğim iyileştirme:** Kurulum menüsüne bir satır eklenmeli:
  "💬 Karşılama Mesajı — Yeni üyeye gidecek karşılama metni ve kanalı".
  Açınca da: "**Sunucuya yeni gelen üyeye şu mesaj gidecek:** [metin alanı:
  Hoş geldin! Kuralları #kurallar kanalından okuyabilirsin.] **Gideceği
  kanal:** #genel [Değiştir] **✅ Kaydedildi.** Yeni üye katıldığında bu
  mesaj gönderilecek."

## P2-5 Yönetime yardım edecek bir arkadaşımı sorumlu yapma

- **Başlangıç durumu varsayımı:** Arkadaşım üye olarak sunucuda; ona
  yönetimde yardım edebileceği bir sorumluluk vermek istiyorum, kaydetmek
  bu görevde şart değil.
- **Adım adım izim:**
  1. Yardım menüsünden "🛡️ Yetkilendirme — 5 commands in Yetkilendirme"
     kategorisini açtım. Listede "`f.[yetki|permission]`: Komut ve panel
     yetkilerini yönetin" ve "`f.[panel-permission|panel-yetki]`: Web paneli
     erişim yetkilerini yönetin" satırlarını gördüm.
  2. Ayrıntı sayfasında alt seçenekleri okudum: "`yetki rol-ekle` - Bir komutu
     kullanabilmesi için belirli bir role yetki verir" ve kullanımı
     "`/yetki rol-ekle komut_adi:<komut> rol:<rol>`". Ayrıca "`yetki
     panel-ekle` - Belirli bir role veya üyeye web panel yetkisi tanımlar"
     ve kullanımı "`/yetki panel-ekle hedef:<hedef> seviye:<seviye>`" var.
  3. **Tahminle ilerledim:** Arkadaşımı "sorumlu yapmak" dediğimde aklıma
     genel yönetici yardımcılığı geldi; ama metin iki ayrı yol gösteriyor.
     Komut başına rol yetkisini mi, web paneli yetkisini mi seçeceğimi
     bilemedim. Rol seçme adımına geldiğimi varsayarak söyleyeceğim şey:
     "Moderatör" rolü.
- **Takıldığım yer:** Burada takıldım: Metin "*Bir komutu kullanabilmesi için
  belirli bir role yetki verir*" diyor; yani yetki komut başına veriliyor.
  Arkadaşıma bütün yönetimi tek seferde verebileceğim, "sorumlu/yardımcı"
  diye bir hazır seçim bulamadım. Hangisinin doğru yol olduğunu metinden
  anlayamadım.
- **Sonuç: Kısmi.** Ölçüt (P2-5 başarı kriteri): "Yetki/rol atama yüzeyine
  ulaştı, bir rol veya üye seçimi adımına geldi ve ne seçtiğini söyledi
  (kaydetme şart değil)." Yetki yüzeylerine ulaştım ve rol seçimi adımını
  metindeki sözdiziminden çıkardım; ama genel "sorumlu yapma" yolunu
  tahminle seçtim, o yüzden tamam diyemem.
- **İstediğim iyileştirme:** Yetki ekranının başına sade bir seçim konulmalı:
  "**Arkadaşın bu sunucuda ne yapacak?** ○ Moderasyona yardım edecek
  (uyarma, mesaj silme) ○ Sadece web panelini kullanacak [Üye seç] **✅
  Kaydedildi.** Moderatör rolü artık uyarma ve mesaj silme yetkisine sahip."

## P2-6 Bot şu an çalışıyor mu, çalışmadığını nasıl anlarım

- **Başlangıç durumu varsayımı:** Bot sunucuda; durumunu sorgulamadım.
- **Adım adım izim:**
  1. Turdaki genel adımda şunu gördüm: "*Botun durumu ve kendi profilin
     hakkında güvenli bilgiler. - `/ping`: Botun yanıt gecikmesi — zararsız,
     hemen dene. - `/about`: Botun sürümü ve çalışma durumu.*"
  2. Yardım listesinde de aynıları var: "`f.[about|botinfo|stats]`: Botun
     sürüm, gecikme ve sistem kullanım bilgilerini gösterir" ve
     "`f.ping`: Botun yanıt gecikmesini ölçer."
  3. Turdaki "Örnekle Dene" önizlemesinde durum satırını gördüm:
     "- Durum: 🟢 Çevrimiçi".
- **Takıldığım yer:** Burada biraz takıldım: Aynı önizlemede üst satırda
  "- 🏓 Bot gecikmesi (canlı): `ölçülemiyor`" yazıyor. Bot çevrimiçiyse
  gecikme neden ölçülemez, anlayamadım; yine de durum satırı açık olduğu
  için cevabımı verebildim.
- **Sonuç: Tamamlandı.** Ölçüt (P2-6 başarı kriteri): "Durum/bilgi/sağlık
  yüzeyine ulaştı ve botun çalışır durumda olduğunu söyleyen metni
  alıntılayabildi." Alıntım: "Durum: 🟢 Çevrimiçi". Ayrıca çalışma
  durumunu gösteren yolun `/about` olduğu bilgisini de buldum.
- **İstediğim iyileştirme:** Madem bu bilgi var, tek ekranda tek cümlede
  daima görünmeli: "**🤖 Kumiho çalışıyor.** Durum: 🟢 Çevrimiçi · Son
  yanıt: 42 ms · Çalışmıyorsa bu ekranda **🔴 Çevrimdışı** görürsün."
  "Ölçülemiyor" gibi ara satırlar bu güveni zayıflatıyor.

## P2-7 Bir ayarı değiştirdim; kaydettim mi kaydetmedim mi, nereden anlarım

- **Başlangıç durumu varsayımı:** Bir ayarı (ör. günlük kanalı) değiştirdim;
  kaydettim mi, emin değilim.
- **Adım adım izim:**
  1. Önümdeki bütün metinlerde "kaydedildi" diyen bir onay aradım. Bulduğum
     tek "Kaydet" satırı bilet panelindeydi: "- 💾 Kaydet [disabled]" —
     yani kapalıydı ve başka bir sisteme aitti.
  2. Bulgularım arasında onay gibi duran tek metin bilet panelinin
     gönderilişiydi: "**✅ Destek Paneli Gönderildi**" ve "*Panel <#2002>
     kanalına gönderildi. Kullanıcılar artık buton üzerinden bilet
     açabilir.*" Bu, benim değiştirdiğim ayarın onayı değil; başka bir
     işin sonucu.
  3. Log ayarı gibi az önce kullandığım yerlerin metinlerinde değişiklik
     sonrası ne göreceğimi söyleyen hiçbir satır yoktu. **Tahminle:**
     "Kaydet butonuna basınca bir şey çıkar" diye düşündüm ama ne çıkacağını
     metinden söyleyemem.
- **Takıldığım yer:** Burada takıldım: Metinler "*Kaydet*" butonunu bir kez
  ve kapalı hâlini gösteriyor; "*kaydedildi*" diyen, neyin kaydedildiğini
  söyleyen bir geri bildirim metni görmedim. O yüzden bir ayarı değiştirip
  kaydettikten sonra "oldu mu olmadı mı" diye tekrar tekrar bakmaktan başka
  yolum kalmıyor.
- **Sonuç: Başarısız.** Ölçüt (P2-7 başarı kriteri): "Bir ayarı değiştirip
  kaydetti ve geri bildirim metninden (kaydedildi/onaylandı vb.)
  değişikliğin işlendiğini doğruladı." Snapshot'ta bu geri bildirimin
  metnine hiç rastlamadım; doğrulama yapamam.
- **İstediğim iyileştirme:** Her kaydetme aynı cümle kalıbıyla bitmeli ve
  kaydın özeti ekranda kalmalı: "**✅ Kaydedildi.** Günlük kanalı artık
  #mod-log. [Ayarı görüntüle] [Geri al] — kaydetmezsen eski ayar geçerli,
  kaybetme korkusu yaşamazsın." Butonun üstünde de "Kaydedilmedi — değişiklik
  bekliyor" uyarısı olmalı.

## Genel olarak takıldığım ortak noktalar

- **Bittiğini söylemeyen ekranlar:** Kurulum ve log tarafında "tamamlandı /
  kaydedildi" metni göremedim (P2-1, P2-2, P2-7). Benim için en önemli
  cümle, işin bittiğini söyleyen cümle; o yok.
- **İngilizce kalan başlıklar:** Yardım açılışı, log/grubu anlatımları ve
  birçok seçenek açıklaması İngilizce veya "*No description.*" durumunda
  geldi (ör. "*Welcome! Use the selection box menu below…*", "*Safely
  performs the log operation.*"). Sunucu sahibi olarak ilk ekrandan
  yardımıma koşacak cümleyi bazen tahminle buldum.
- **Görünmez satırlar:** "*[iç ayrıntı gizlendi]*" satırları bazı yerlerin
  adını saklıyor (örn. karşılama). Böyle yerlerde yol tamamen kapanıyor
  (P2-4).
- **İki yol gösterip seçim yaptırmayan metinler:** Yetki ve log ayarlarında
  iki ayrı kapı (komut/panel, bot içi/web tarafı) var; hangisinin benim
  işim için doğru olduğunu metin söylemiyor (P2-2, P2-5).

## Özet tablo

| Görev | Sonuç | En kısa sebep |
|---|---|---|
| P2-1 Kurulum | Kısmi | Ana menüye ulaştım; adımlar ve kapanış mesajı yok |
| P2-2 Günlük kanalı | Kısmi | Seçtiğim sözdizimini buldum; tür seçimi ve onay metni yok |
| P2-3 Moderasyon paneli | Tamamlandı | Panel girişi ve butonları metinden listeledim |
| P2-4 Karşılama mesajı | Başarısız | Ayar yüzeyi önümdeki metinlerde yok |
| P2-5 Yardımcıya yetki | Kısmi | Yüzeyler var ama "sorumlu yap" yolu tahmin istiyor |
| P2-6 Bot çalışıyor mu | Tamamlandı | "Durum: 🟢 Çevrimiçi" satırını alıntılayabildim |
| P2-7 Kaydedildi mi | Başarısız | "Kaydedildi" geri bildirimi metinlerde yok |
