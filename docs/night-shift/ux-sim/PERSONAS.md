# UX-SIM2 — 5 Persona Görev Setleri

Kaynak kod bilmeyen 5 personanın, **SURFACE snapshot'larıyla** (kullanıcıya görünen
komut/panel/buton/mesaj metinleri) yapacağı görevler ve başarı ölçütleri.
Görevler ürün koduna bakılarak değil, yalnız kullanıcı yüzeyinden türetilebilir
olacak şekilde yazılmıştır: personaya verilecek metin yalnızca **Görev** alanıdır.

## Kullanım kuralları

- Simülatörü oynayan kişi/yapay zeka, personaya yalnız **Görev** metnini okur.
  **Başarı kriteri** ve **Tuzak notu** değerlendirici içindir, personaya verilmez.
- Persona, o an önündeki snapshot'ta gördüğü metin/etiket dışında bilgi kullanamaz;
  komut adı **uyduramaz**, snapshot'ta geçmeyen bir terimi biliyor sayılamaz
  (bkz. RUBRIC.md "0 bilgiyle testi").
- Her adımda persona şunları söyler: (1) ne yapmak istiyorum, (2) hangi seçeneği
  neden seçiyorum, (3) ekranda ne gördüm (alıntı). Bu kayıt RUBRIC.md'deki forma işlenir.
- **Tuzak notu** bir tahmindir: simülasyon öncesi "burada takılması beklenir" öngörüsüdür.
  Gerçek takılma yaşanırsa alıntısıyla kaydedilir; yaşanmazsa tahmin boşa çıkmış olur,
  bu da bir bulgudur. Tuzak notunda cevabın kendisi (doğru komut/panel yeri) görev
  metnine yazılmaz.

## P1 — Acemi Üye (TR)

- **Profil:** Sunucuya bugün katıldı, botu ilk kez görüyor, teknik bilgisi yok, telefondan kullanıyor.
- **Beklentisi:** "Bana ne olduğunu anlatın, ilk adımım ne olsun, kaybolmayayım."

### P1-1 Turu baştan sona tamamlama
- **Görev:** "Bu bota ilk kez bakıyorum. Bana sunucuyu ve botu tanıtan turu baştan sona bitirmek istiyorum; yarısında bırakmak istemiyorum."
- **Başarı kriteri:** Turu başlatan yüzeye ulaştı, turdaki tüm adımları sırayla geçti ve tur sonunda görüntülenen tamamlama/son mesajını gördü. Yarıda kapatma veya "sonra bakarım" diyerek çıkma başarısız sayılır.
- **Tuzak notu:** Turun yardım/komut listesinden mi yoksa ayrı bir hoş geldin mesajından mı başlayacağını arayabilir; tur butonunun hangisi olduğunu mobilde gözden kaçırabilir.

### P1-2 İlk parayı kazanma yolunu bulma
- **Görev:** "Hiç param yok. Bu botta param olabilmesi için ilk ne yapmam gerekiyor, onu bulup ilk paramı kazanmak istiyorum."
- **Başarı kriteri:** Para kazandıran bir eylemi (snapshot'ta kazanç olarak sunulan bir komut/buton) buldu, eylemi tamamladı ve bakiyesinin arttığını gördü veya kazanç mesajını okudu.
- **Tuzak notu:** Kazancın dükkânda mı oyunda mı olacağını karıştırabilir; oyunları "para kazanma yolu" sanıp iş/ödül kapısını geç bulabilir.

### P1-3 Bakiyeyi görme
- **Görev:** "Cüzdanımda ne kadar param olduğunu görmek istiyorum."
- **Başarı kriteri:** Bakiye/cüzdan yüzeyine ulaştı, ekrandaki tutarı doğru okuyup söyleyebildi.
- **Tuzak notu:** Bakiye ile seviye/puan gösterimini karıştırıp yanlış sayıyı cevap olarak verebilir.

### P1-4 Seviyeyi görme
- **Görev:** "Bu sunucuda benim seviyem ne, onu öğrenmek istiyorum."
- **Başarı kriteri:** Kendi profil/seviye yüzeyine ulaştı, seviyesini ve (varsa) bir sonraki seviyeye kalanını okudu.
- **Tuzak notu:** Seviye bilgisini para/cüzdan ekranında arayabilir; iki gösterimin aynı panelde olup olmadığını bilemez.

### P1-5 Arkadaşına para gönderme
- **Görev:** "Arkadaşıma biraz paramdan göndermek istiyorum. Nasıl yapıldığını bulmak istiyorum."
- **Başarı kriteri:** Transfer/para gönderme yüzeyine ulaştı, alıcı ve tutar alanlarını doldurdu, işlemin onay adımına ulaştı (onaylayıp onaylamaması bu görevde ölçü değil; onay adımına varmak yeterlidir).
- **Tuzak notu:** Gönderme işleminin komutta mı buton panelinde mi olduğunu tahmin edemeyebilir; tutarı yazacağı alanı alıcı alanıyla karıştırabilir.

### P1-6 Yardım/komut listesini bulma
- **Görev:** "Yapamadığım bir şey olursa botun içinde nereden yardım alırım, hangi komutlar var diye bakmak istiyorum."
- **Başarı kriteri:** Yardım yüzeyine ulaştı ve en az bir kategori/komut listesini açıp içindekileri gördüğünü doğruladı.
- **Tuzak notu:** Yardımı sohbet kanalına yazarak arayabilir; yardımın tek komut mu kategori menüsü mü olduğunu ilk bakışta anlayamayabilir.

### P1-7 Dükkânı bulma
- **Görev:** "Param olunca buradan bir şey satın alabiliyor muyum, alabiliyorsam nereden bakılır onu bulmak istiyorum."
- **Başarı kriteri:** Dükkân/mağaza yüzeyine ulaştı ve ürün listesini gördüğünü söyledi (satın alma şart değil).
- **Tuzak notu:** "Dükkân" adlandırmasını profil/seviye ekranında arayabilir; paranın harcandığı yeri kazandığı yerden ayrı beklemeyebilir.

## P2 — Sunucu Sahibi (TR)

- **Profil:** Topluluğu yeni kurdu, teknik değil, "işler yolunda gitsin" istiyor. Masaüstünden kullanıyor.
- **Beklentisi:** "Ben teknik bir şey öğrenmek istemiyorum; kur, çalışsın, sorun çıkarsa göreyim."

### P2-1 Kurulumu tamamlama
- **Görev:** "Sunucumu bu botla kurmak istiyorum. Kurulum akışını baştan sona tamamlamak istiyorum."
- **Başarı kriteri:** Kurulumu başlatan yüzeye ulaştı, akıştaki soru/adımları cevapladı ve kurulumun bittiğini söyleyen kapanış mesajını gördü.
- **Tuzak notu:** Kurulumun tek mesajlık sihirbaz mı adım adım panel mi olduğunu bilemez; hangi adımda olduğunu gösteren işaretleri kaçırabilir.

### P2-2 Log kurulumunu tamamlama
- **Görev:** "Kimin girip çıktığını, mesaj silinirse ne olduğunu görebilmek için bir günlük/kayıt kanalı ayarlamak istiyorum."
- **Başarı kriteri:** Log/günlük ayarının olduğu yüzeye ulaştı, bir kanal seçti ve ayarın kaydedildiğini gösteren onayı gördü.
- **Tuzak notu:** Ayarı Discord'un kendi denetim/günlük ekranında arayabilir; botun genel ayarları ile log ayarının aynı yerde olduğunu varsayamayabilir.

### P2-3 Moderasyon panelini bulma
- **Görev:** "Biri kuralları bozarsa bot üzerinden nereden müdahale edebileceğimi bulmak istiyorum; şimdi kimseyi cezalandırmayacağım, sadece yerini öğrenmek istiyorum."
- **Başarı kriteri:** Moderasyon panelinin girişine ulaştı ve panel açıldığında görünen eylem seçeneklerini (uyarma, susturma vb.) listelebildi.
- **Tuzak notu:** Tek tek komutlar sanıp komut listesinde cezaları arayabilir; panelin ayar menüsünden mi komuttan mı açıldığını bilemez.

### P2-4 Karşılama mesajı ayarlama
- **Görev:** "Sunucuya yeni gelen birini karşılayan bir mesaj olsun istiyorum; kendim yazıp ayarlamak istiyorum."
- **Başarı kriteri:** Karşılama/hoş geldin ayarına ulaştı, bir metin yazdı ve kaydettiğini gösteren onayı gördü.
- **Tuzak notu:** Mesajı doğrudan karşılama kanalına yazmanın yeterli olduğunu sanabilir; ayarın kanalı mı metni mi sorduğunu karıştırıp yanlış alana yazabilir.

### P2-5 Yardımcıya yetki verme
- **Görev:** "Yönetim işlerine yardım edecek bir arkadaşımı sorumlu yapmak istiyorum; botun ayarlarından bunu nasıl yapacağımı bulmak istiyorum."
- **Başarı kriteri:** Yetki/rol atama yüzeyine ulaştı, bir rol veya üye seçimi adımına geldi ve ne seçtiğini söyledi (kaydetme şart değil).
- **Tuzak notu:** Discord rol ekranı ile bot içi yetki panelini karıştırabilir; "kim yönetici sayılır" ayarının yerini tahmin edemeyebilir.

### P2-6 Botun çalışıp çalışmadığını anlama
- **Görev:** "Bot şu an çalışıyor mu, çalışmadığını nasıl anlarım onu öğrenmek istiyorum."
- **Başarı kriteri:** Durum/bilgi/sağlık yüzeyine ulaştı ve botun çalışır durumda olduğunu söyleyen metni alıntılayabildi.
- **Tuzak notu:** Botu özel mesajdan yoklamaya çalışabilir; durum bilgisinin ayrı bir komutta olduğunu beklemeyebilir.

### P2-7 Değişikliğin kaydedildiğini anlama
- **Görev:** "Bir ayarı değiştirdim; kaydettim mi kaydetmedim mi, kaydedildiyse nereden anlarım bilmek istiyorum."
- **Başarı kriteri:** Bir ayarı değiştirip kaydetti ve geri bildirim metninden (kaydedildi/onaylandı vb.) değişikliğin işlendiğini doğruladı.
- **Tuzak notu:** Kaydet butonunu fark etmeyip otomatik kaydedildi sanabilir; geri bildirimi kaçırıp tekrar tekrar kaydetmeye kalkabilir.

## P3 — Moderatör (TR)

- **Profil:** Her gün moderasyon yapıyor, hızlı ve emin adımlar istiyor. Masaüstünden kullanıyor.
- **Beklentisi:** "Paneli açayım, işlemi yapayım, sonucunu göreyim. Arada kaybolmayayım."

### P3-1 Uyarı verme
- **Görev:** "Kural ihlali yapan üyeyi, gerekçesini de yazarak uyarmak istiyorum."
- **Başarı kriteri:** Moderasyon panelinden uyarma eylemini seçti, hedef üyeyi ve gerekçeyi girdi, uyarının verildiğini gösteren onay/sonuç mesajını gördü.
- **Tuzak notu:** Uyarının panelden mi komuttan mı verileceğini ilk seferde bilemeyebilir; gerekçe yazma alanının adımın neresinde olduğunu arayabilir.

### P3-2 Uyarı geçmişini görme
- **Görev:** "Bu üyenin daha önce uyarıldığı oldu mu, geçmişini görmek istiyorum."
- **Başarı kriteri:** Geçmiş görüntüleme yüzeyine ulaştı, üyeyi seçti/aramaya aldı ve geçmiş kayıt listesini gördüğünü doğruladı (kayıt olmasa bile "kayıt yok" metnini okumak başarıdır).
- **Tuzak notu:** Geçmişi üyeye özel mesajda arayabilir; geçmişin panel içinde ayrı bir sekme/buton olduğunu tahmin edemeyebilir.

### P3-3 Yetki hatasında yönlendirmeyi izleme
- **Görev:** "Yetkim olmadığı bir işlemi deneyeceğim ve hata alacağım. Hatanın bana ne yapmamı söylediğini okuyup o yönlendirmeyi izlemek istiyorum."
- **Başarı kriteri:** Hata mesajındaki yönlendirmeyi (önerilen komut/panel/kişi) aynen izledi ve önerilen hedef yüzeye ulaştı. Yönlendirmeyi okumadan deneme-yanılmaya girerse kısmi sayılır (bkz. RUBRIC.md).
- **Tuzak notu:** Hata metnini okumadan tekrar denemeye kalkabilir; yönlendirmenin hata mesajının içinde mi yanında mı olduğunu kaçırabilir.

### P3-4 Paneli en kısa yoldan açma
- **Görev:** "Oturumu yeni açtım. Moderasyon panelini en kısa yoldan nasıl açarım, doğrudan onu yapmak istiyorum."
- **Başarı kriteri:** Yardım/komut listesine uğramadan panelin giriş komutunu doğrudan yazdı ve paneli açtı. Adım sayısı RUBRIC.md'de kayıt altına alınır.
- **Tuzak notu:** Panelin her seferinde aynı yoldan açılıp açılmadığını bilemeyebilir; açılış komutunu unutup listede arayabilir.

### P3-5 Toplu mesaj silme
- **Görev:** "Kanalı kirleten son mesajları topluca temizlemek istiyorum."
- **Başarı kriteri:** Toplu silme eylemini seçti, silinecek sayıyı belirledi ve işlem öncesi onay adımına ulaştı; sayı sınırı gibi bir kısıt varsa bunu metinden okuduğunu söyledi.
- **Tuzak notu:** Onay adımını beklemeyebilir, sayı alanının nerede olduğunu arayabilir; tek mesaj silme ile toplu silmeyi karıştırabilir.

### P3-6 Susturma / zaman aşımı uygulama
- **Görev:** "Bir üyeyi bir süre konuşturmamak istiyorum."
- **Başarı kriteri:** Susturma/zaman aşımı eylemini seçti, süreyi belirledi ve uygulandığını gösteren mesajı gördü.
- **Tuzak notu:** Süre birimini (dakika/saat/gün) karıştırarak yanlış süre girebilir; kalıcı yasak ile süreli susturmayı aynı menüde arayabilir.

### P3-7 Yapılan işlemlerin kaydını görme
- **Görev:** "Bu hafta moderasyonda neler yapılmış, kayıtlara bakmak istiyorum."
- **Başarı kriteri:** Mod-log/geçmiş kayıt yüzeyine ulaştı ve kayıt listesini gördüğünü doğruladı.
- **Tuzak notu:** Kaydı sohbet kanalında geriye kaydırarak arayabilir; kayıtların ayrı kanalda/panelde olduğunu tahmin edemeyebilir.

## P4 — English Admin (EN)

- **Profil:** English-speaking, setting the server up from scratch; the whole flow must be in English.
- **Expectation:** "Everything I see — setup, panels, errors — should speak English. If I see Turkish anywhere, that's a failure to report."

### P4-1 Verify language via /language
- **Task:** "I want to make sure the bot speaks English on this server. I'll check the language setting and set it to English if it isn't already."
- **Success criterion:** Reached the /language surface, selected English (or confirmed the current language is already English from the visible state), and saw the confirmation in English.
- **Trap note:** May look for the language setting in Discord's own client settings first; may not expect a per-server vs per-user scope choice.

### P4-2 Complete the full setup in English
- **Task:** "Set up the bot on this server from scratch, start to finish — all in English."
- **Success criterion:** Started setup, progressed through every step with all visible text in English, and saw the completion message in English. One Turkish step fails the "all English" part (record it as the stuck point, see RUBRIC.md).
- **Trap note:** May not notice the step where the text switches language; later steps may be assumed English without checking.

### P4-3 Find help in English
- **Task:** "Find out which commands exist. I want the help listing, and I want it in English."
- **Success criterion:** Reached the help surface and opened at least one category/command list whose visible labels are all in English.
- **Trap note:** Category names or button labels may stay in Turkish while body text is English; the persona must check labels, not just prose.

### P4-4 Error message language
- **Task:** "I'll trigger a simple mistake (e.g. using a command wrong) and read the error. I want to know if the error tells me, in English, what to do next."
- **Success criterion:** Produced/recognized an error message that is fully in English and states the corrective next step; the persona can quote that guidance.
- **Trap note:** Error text may be half Turkish; guidance may be missing entirely (dead-end error), which the persona should report rather than guess around.

### P4-5 Set up the log channel in English
- **Task:** "Set up a logging channel so moderation actions and joins/leaves get recorded here."
- **Success criterion:** Reached the log settings surface (all labels in English), chose a channel, and saw the saved confirmation in English.
- **Trap note:** The log setting may live under a general settings panel whose headings are translated differently; channel selection may be assumed to be free text.

### P4-6 Warn a member in English
- **Task:** "Find the moderation panel and warn a member, with a reason — in English."
- **Success criterion:** Opened the moderation panel with English labels, issued a warning with a reason, and saw the result message in English.
- **Trap note:** Panel buttons may be Turkish while the surrounding text is English; the reason field's position in the flow may be unclear at first glance.

### P4-7 Leveling surface in English
- **Task:** "How do members level up on this server? Find where that is shown."
- **Success criterion:** Reached the leveling/rank surface in English and read back at least one concrete fact (own rank, how XP is earned, or a listed command).
- **Trap note:** May confuse the leveling surface with the economy/wallet surface; reward settings (if any) may be looked for in the wrong panel.

## P5 — Etkinlik Yöneticisi (TR, güç kullanıcısı)

- **Profil:** Çekiliş, ses odaları, formlar ve seviye ödülleri ayarlayacak; ileri düzey kullanıcı, adımları tek tek okumaz, tarar.
- **Beklentisi:** "Kurulum sihirbazı önümde dursun, değerleri gireyim, bittiğini göreyim — hepsi bu."

### P5-1 Çekiliş başlatma
- **Görev:** "Hafta sonu için bir çekiliş başlatmak istiyorum; ödülü ve süresini de belirlemek istiyorum."
- **Başarı kriteri:** Çekiliş girişine ulaştı, ödül ve süre alanlarını doldurdu, çekilişin başladığını söyleyen onayı gördü ve çekiliş mesajının oluştuğunu doğruladı.
- **Tuzak notu:** Ödül/süre/kanal alanlarının hangi adımda olduğunu tahmin edemeyebilir; başlatmayı mesajdan mı panelden mi yapacağını arayabilir.

### P5-2 Özel ses odası kurma
- **Görev:** "Herkesin girip kendine özel ses odası kurabildiği kalıcı özel ses odası düzenini kurmak istiyorum."
- **Başarı kriteri:** Özel ses odası kurulum yüzeyine ulaştı, gerekli kanal seçimini yaptı ve kurulumun tamamlandığını gösteren onayı gördü.
- **Tuzak notu:** Normal bir ses kanalı açmanın yeterli olduğunu sanabilir; tek seferlik oda açma ile kalıcı kurulumu karıştırabilir.

### P5-3 Form oluşturma
- **Görev:** "Üyelerin dolduracağı bir başvuru/katılım formu oluşturmak istiyorum; içine en az bir soru eklemek istiyorum."
- **Başarı kriteri:** Form oluşturma sihirbazına ulaştı, en az bir soru ekledi ve formu bitirdiğini gösteren kapanış/onay mesajını gördü.
- **Tuzak notu:** Soru ekleme adımında seçimini doğrulayan bir geri bildirim göremezse "kaydedildi mi" diye tereddüt edebilir ve adımı tekrarlayabilir.

### P5-4 Seviye ödül rolü belirleme
- **Görev:** "Belirli bir seviyeye ulaşan üyeye ödül olarak bir rol verilmesini ayarlamak istiyorum."
- **Başarı kriteri:** Seviye ödül ayarına ulaştı, seviye ve rol seçimini yaptı ve kaydın alındığını gösteren onayı gördü.
- **Tuzak notu:** Ödül ayarının seviye panelinden mi rol/yetki panelinden mi yapılacağını bilemeyebilir; rol listesinde botun rol verip veremeyeceğine dair bir uyarıyı arayabilir.

### P5-5 Çekilişi erken bitirme
- **Görev:** "Başlatılmış bir çekilişi süresinden önce bitirip kazananı açıklamak istiyorum."
- **Başarı kriteri:** Çekilişi bitirme eylemini buldu, onay adımını geçti (veya onay gerekmediğini gördü) ve kazananın açıklandığı sonuç mesajını okudu.
- **Tuzak notu:** Bitirme kontrolünün çekiliş mesajında mı yönetim panelinde mi olduğunu arayabilir; süreyi beklemeden bitirilebileceğini tahmin edemeyebilir.

### P5-6 Öneri toplama düzenini kurma
- **Görev:** "Üyelerin öneri bırakabildiği bir düzen kurmak istiyorum; önerilerin gideceği yeri belirlemek istiyorum."
- **Başarı kriteri:** Öneri kurulum/ayar yüzeyine ulaştı, kanal seçimini yaptı ve düzenin aktif olduğunu gösteren onayı gördü.
- **Tuzak notu:** Öneri kutusunun bir panel mi kanal mı olduğunu bilemeyebilir; kurulumun form sihirbazından ayrı olduğunu tahmin edemeyebilir.

### P5-7 En aktif üyeleri listeleme
- **Görev:** "Etkinlik ödülü için en aktif üyeleri listelemek istiyorum."
- **Başarı kriteri:** Sıralama/liderlik tablosu yüzeyine ulaştı ve listedeki ilk üyeleri (isim veya sıra bilgisiyle) söyleyebildi.
- **Tuzak notu:** Sıralamanın seviye panelinden mi ayrı komuttan mı geldiğini arayabilir; para sıralaması ile seviye sıralamasını karıştırabilir.
