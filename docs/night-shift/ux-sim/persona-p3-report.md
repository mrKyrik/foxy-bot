# P3 raporum — Moderatör gözünden denedim

Ben her gün moderasyon yapan bir moderatörüm. Paneli açıp işlemi yapıp sonucunu görmek isterim; arada kaybolmak istemem. Aşağıdaki yedi görevi, önümdeki ekran metinlerine bakarak tek tek çözmeye çalıştım. Metinlerde geçmeyen bir şeyi bildiğimi varsaymadım; takıldığım yerde tahminle yürüdüm ve tahmin ettiğim yeri açıkça işaretledim.

Her görevde sonucumu üç sözden biriyle yazdım: **Tamamlandı** (ölçüdeki sonuca vardım), **Kısmi** (yolun bir kısmını yürüdüm ama ölçüdeki son görüntüyü metinlerden doğrulayamadım), **Başarısız** (yolu bulamadım).

Özetim: 2 tamamlandı, 4 kısmi, 1 başarısız.

---

## P3-1 Uyarı verme

**Başlangıç varsayımı:** Moderatör rolüm var, paneli açabiliyorum. Karşımda kuralı bozan bir üye var; adını ve uyarma gerekçemi biliyorum, metin yazmak istiyorum.

**Adım adım izim:**

1. Önce moderasyon panelini açtım. Panelde şu yazıyor: "Lütfen yapmak istediğiniz işlemi aşağıdaki butonlardan seçin. Yıkıcı işlemler onay aşamasından geçer." Altında da işlemler sayılıyor: "Üye İşlemleri: Kick • Ban • Softban • Mute/Unmute • Unban" ve Kanal İşlemleri: "Purge • Nuke • Lock/Unlock • Slowmode".
2. Butonlara baktım: "👢 Kick", "🔨 Ban", "🧹 Softban", "⏱️ Mute/Unmute", "✅ Unban", "🧹 Purge", "☢️ Nuke", "🔒 Lock / Unlock", "⏳ Slowmode". **Uyarı butonu yok.** Gerekçemi yazacağım bir uyarı adımı bu panelde görünmüyor.
3. O zaman komut listesinde "uyarı" diye aradım. Listede "`f.warn`: Bir üyeye uyarı verir ve veritabanına kaydeder" satırını buldum — tam istediğim iş gibi duruyor.
4. Uyarı komutunun yardım sayfasına gittim.Orada üyeyi ve gerekçeyi nasıl yazacağım yok. Sayfada sadece şu var: "No comprehensive description provided." ve "`warn add` - No description." Yani komutun adı var, açıklaması yok, üye ve gerekçe yazacağım yer yok.

**Sonuç: Başarısız.** Ölçü: "Moderasyon panelinden uyarma eylemini seçti, hedef üyeyi ve gerekçeyi girdi, uyarının verildiğini gösteren onay mesajını gördü." Panelde uyarma eylemi yok; komut yolunda da üye/gerekçe yazma biçimi ve sonuç mesajı metinlerde geçmiyor. İki kapı da kapalıydı.

**Takıldığım yerler:**

- Burada takıldım: panelde uyarı butonu aradım çünkü panelin kendi metni "yapmak istediğiniz işlemi aşağıdaki butonlardan seçin" diyor ama sayılan işlemlerin arasında uyarı yok.
- Burada takıldım: "`f.warn`: Bir üyeye uyarı verir ve veritabanına kaydeder" satırına güvenip yardım sayfasına gittim çünkü liste sayfasının altında "*Use f.help [command] for precise argument rules.*" (kesin kullanım için yardım) yazıyor ama uyarı sayfasında kural yerine "No description." yazıyor.

Tahminle şuraya kadar yürüdüm: komut listesi sayfalarındaki kısa satırları görüp uyarının verilebildiğini anladım ama nasıl yazacağımı tahmin edemedim; uydurma bir yazım denemedim çünkü yanlış üyeye giden bir uyarı atmak istemem.

**İyileştirme önerim:** Panelde "⚠️ Uyarı Ver" butonu olsun; basınca açılan kutuda "Üye" ve "Gerekçe (zorunlu)" alanları görünsün. Sonuç mesajı da şöyle olsun: "✅ Uyarı verildi: @üye — Gerekçe: ... Uyarının geçmişte görünmesi için: `/kayit uyarilar`". Uyarı komutunun yardım sayfasına da üye ve gerekçeyi nasıl yazacağım tek satırda yazsın.

---

## P3-2 Uyarı geçmişini görme

**Başlangıç varsayımı:** Aynı üyenin daha önce uyarılıp uyarılmadığını merak ediyorum. Üyeyi etiketleyebiliyorum.

**Adım adım izim:**

1. Önce panelde geçmiş için bir buton aradım. Paneldeki butonlar yine Kick, Ban, Softban, Mute/Unmute, Unban, Purge, Nuke, Lock/Unlock, Slowmode — geçmişe bakan bir buton yok.
2. Komut listesinde "`f.kayit`: Kayit komutlarini yonetir (liste, uyarilar, uyari-sil)" satırını gördüm ve kayıt sayfasına baktım. Orada "`kayit uyarilar` - Bir üyenin uyarı kayıtlarını listeler" yazıyor; tam aradığım şey.
3. Uyarılar sayfasında kullanım tek satırda verilmiş: "`/kayit uyarilar user:@member`". Buradan üyeyi seçip komutu çalıştıracağımı anladım.

**Sonuç: Kısmi.** Ölçü: "Geçmiş görüntüleme yüzeyine ulaştı, üyeyi seçti ve geçmiş kayıt listesini gördüğünü doğruladı." Yüzeye ulaştım ve üyeyi yazacağım yeri buldum; ama liste ekranının kendisi — kayıtlar varsa liste, yoksa "kayıt yok" yazısı — önümdeki metinlerde geçmiyor. O yüzden "geçmişi gördüm" diyemem, sadece "geçmişi açacak komutu ve üye yazma yerini buldum" diyebilirim.

**Takıldığım yerler:**

- Burada takıldım: kullanım satırında üye köşeli parantezle "[@member]" yazılmış çünkü metin "opsiyonel mi, boş bırakırsam kimin geçmişi gelir?" demiyor. Üyeyi yazarak ilerledim ama boş bırakmanın ne yapacağını bilemedim.
- Burada takıldım: uyarılar sayfasının açıklaması İngilizce "List a member's warnings." olarak duruyor çünkü sayfanın üstündeki grup açıklaması Türkçe ("Bir üyenin uyarı kayıtlarını listeler") ama sayfanın kendi başlığı İngilizce. İkisi de aynı işi söylüyor; yine de aynı ekranda iki dil görünce bir an yanlış sayfada mıyım diye duraksadım.

Tahminim: üyeyi yazıp komutu çalıştırırsam geçmiş listesi gelir; ama listenin nasıl görüneceğini, hiç uyarısı olmayan üyede ne yazacağını metinlerden bilemedim.

**İyileştirme önerim:** Kayıt yokken ekranda açıkça şöyle yazsın: "Bu üyenin uyarı kaydı yok." Varsa listedeki her satırda tarih, gerekçe ve uyarıyı veren görünsün. Üye alanının yanına da "(zorunlu)" yazılsın, köşeli parantezle belirsizlik kalmasın.

---

## P3-3 Yetki hatasında yönlendirmeyi izleme

**Başlangıç varsayımı:** Yetkim olmayan bir işlemi (örnek olarak birini atmayı) deneyeceğim ve hata alacağım. Hatayı okuyup ne yapmam gerektiğini izlemek istiyorum.

**Adım adım izim:**

1. Yetkim olmayan işlemi denedim ve karşıma şu ekran geldi: "**❌ Yetki reddedildi** — Bu komutu kullanabilmek için şu yetki(ler) gerekiyor: `kick_members`. Doğru kullanım için `f.help kick` yazabilirsiniz." Altında bir de "❓ Yardım" butonu var.
2. Hatayı okumadan tekrar denemedim; yazılanı aynen yaptım: yardım istedim (`f.help kick` yazdım / Yardım butonuna bastım).
3. Yardım yüzeyine ulaştım. Yani hatanın gösterdiği hedefe vardım.

**Sonuç: Tamamlandı.** Ölçü: "Hata mesajındaki yönlendirmeyi aynen izledi ve önerilen hedef yüzeye ulaştı." Yönlendirmeyi okudum ve önerilen yere (yardım) ulaştım. Ama dürüst olayım: ulaştığım yer işimi çözmedi, sadece komutun ne işe yaradığını anlatıyor. Aşağıdaki takılma tam da bu yüzden önemli.

**Takıldığım yerler:**

- Burada takıldım: hata "`kick_members`" yetkisi gerekiyor diyor çünkü metin bu yetkinin kimde olduğunu, bende olmadığını ve nasıl alacağımı söylemiyor. Yetki adı bana bir şey demiyor; "bu yetki kimde var?" sorusunun cevabı ekranda yok.
- Burada takıldım: benzer bir hata ekranında "Bu komutu kullanmak için Web Panel üzerinden atanan özel role sahip değilsiniz." yazıyor çünkü aynı hata iki ayrı biçimde karşıma çıktı ama ikisinde de aynı son satır var: "Doğru kullanım için `f.help kick` yazabilirsiniz." Yani hangi durumda olursam olayım, önerilen tek adım yardım istemek. Yetkiyi kimden isteyeceğim, hangi rolün gerekli olduğu, hiçbir yerde yazmıyor.

Tahminim yok bu görevde; hatanın dediğini birebir yaptım ve vardım. Ama varmam gereken asıl yer (yetkiyi alıp işi yapabileceğim yer) metinlerde yok.

**İyileştirme önerim:** Hata metni şöyle olsun: "❌ Bu işlemi yapmak için Moderatör rolü gerekli. Rolün yoksa sunucu sahibinden ya da yöneticinden rolünü yükseltmesini iste. Komutun ne yaptığını görmek için `f.help kick`." Özel rol gereken durumda da rolün adı ve kimin verdiğini yazan bir satır olsun.

---

## P3-4 Paneli en kısa yoldan açma

**Başlangıç varsayımı:** Oturumu yeni açtım, hiçbir ekran açık değil. Paneli yardım listesine uğramadan, doğrudan açmak istiyorum.

**Adım adım izim:**

1. Panelin giriş satırını hatırladım ve doğrudan yazdım: "`/modpanel`". Bu yazımı panelin yardım satırında gördüm: "**Usage:** `{prefix}modpanel` • `/modpanel`" ve altında "Eğik çizgili kullanım: `/modpanel`". Liste sayfasında da "`f.[modpanel|mod_panel]`: Butonlu moderatör kontrol panelini açar" yazıyordu.
2. Tek adımda panel açıldı; başlığı "**🛡️ Moderatör Kontrol Paneli**" ve altında "Lütfen yapmak istediğiniz işlemi aşağıdaki butonlardan seçin."

**Sonuç: Tamamlandı.** Ölçü: "Yardım/komut listesine uğramadan panelin giriş komutunu doğrudan yazdı ve paneli açtı." Toplam 1 adımda, listeye hiç bakmadan açtım. Bu görevdeki en rahat deneyimdi.

**Takıldığım yer:**

- Küçük bir duraksama yaşadım ama takılmadım: aynı komut üç biçimde yazılmış — "`{prefix}modpanel`", "`f.modpanel`", "`/modpanel`" — çünkü metinler önekli ve eğik çizgili yazımları yan yana gösteriyor. Hangisini yazacağımı düşünmedim bile değil; eğik çizgili satırı seçtim çünkü turdaki örnekte "Şöyle yazabilirsin: `f.modpanel`" diyordu ama komut sayfasında eğik çizgili kullanım "`/modpanel`" diye ayrıca verilmiş. İki yazım da işe yarıyor gibi duruyor; ben eğik çizgiliyi seçtim.

**İyileştirme önerim:** Bu küçük karışıklık için bir şey değiştirmezdim; ama istenirse komut sayfasında tek satır yeter: "Paneli açmak için `/modpanel` yaz (önekle yazıyorsan: `f.modpanel`)."

---

## P3-5 Toplu mesaj silme

**Başlangıç varsayımı:** Bir kanalı kirleten son mesajları topluca silmek istiyorum. Kaç mesaj silineceğini ben seçmek, silmeden önce de onay görmek istiyorum.

**Adım adım izim:**

1. Paneli açtım; kanal işlemlerinin arasında "🧹 Purge" butonunu gördüm. Panelin üst yazısı "Yıkıcı işlemler onay aşamasından geçer." diyor; bu, silme işleminden önce onay göreceğime dair bir söz.
2. Komut sayfasına da baktım: "**Usage:** `{prefix}purge [amount]` • `/purge amount:25`" ve kısa açıklama "Kanaldan belirtilen sayıda mesajı toplu olarak siler". Yani sayı yazacağım yer "amount" alanı; örnek 25 verilmiş.
3. 25 sayısını yazdım; ama yazdıktan sonra karşıma çıkacak onay ekranı — kaç mesaj silineceğini onaylayacağım yer — metinlerde geçmiyor. Panelin girişindeki genel sözden başka bir şeyim yok.

**Sonuç: Kısmi.** Ölçü: "Toplu silme eylemini seçti, silinecek sayıyı belirledi ve işlem öncesi onay adımına ulaştı; sayı sınırı gibi bir kısıt varsa bunu metinden okuduğunu söyledi." Eylemi seçtim ve sayıyı belirledim; onay adımına ulaştığıma dair elimde metin yok, sayı sınırını da hiçbir yerde okumadım (olduğunu da olmadığını da bilmiyorum).

**Takıldığım yerler:**

- Burada takıldım: kullanım satırında sayı köşeli parantezle "[amount]" yazılmış çünkü metin sayı yazmazsam kaç mesajın silineceğini söylemiyor. Ben örnekteki gibi 25 yazdım ama "yazmasam ne olur?" sorusunun cevabı yok.
- Burada takıldım: onay adımı bekledim çünkü panel "Yıkıcı işlemler onay aşamasından geçer" diyor ama toplu silmeye özel onay ekranının metni önümdeki metinlerde yok. Onay ekranı var mı, kaç mesaj silineceğini orada görüyor muyum, bilemedim.

Tahminim: sayıyı yazıp gönderdiğimde bir onay gelir; ama onay metnini görmeden "onaya ulaştım" diyemem, o yüzden buraya tahminle ilerledim.

**İyileştirme önerim:** Onay ekranında şöyle yazsın: "Bu kanaldaki son 25 mesaj silinecek. Emin misin? [Evet, sil] [Vazgeç]" ve sayı alanının yanında sınır açıkça yazsın: "1–100 arası bir sayı yaz." Sayı yazmanın zorunlu olduğu da köşeli parantez yerine "(zorunlu)" ile belli olsun.

---

## P3-6 Susturma / zaman aşımı uygulama

**Başlangıç varsayımı:** Bir üyeyi bir süre konuşturmamak istiyorum. Süreyi dakika olarak ben belirlemek istiyorum.

**Adım adım izim:**

1. Panelde "⏱️ Mute/Unmute" butonunu seçtim çünkü panelin işlem listesinde "Üye İşlemleri: Kick • Ban • Softban • Mute/Unmute • Unban" yazıyor. Ama panelin devamında süre yazacağım ekranın metni önümdeki metinlerde yok; panel girişinde bitiyor.
2. Komut yoluna baktım. Liste sayfasında "`f.timeout`: Bir üyeyi belirtilen süre boyunca susturur" satırı var. Komut sayfasında kullanım şöyle verilmiş: "`/timeout timeout user:@member minutes:10 reason:reason`" ve altında "`{prefix}timeout timeout <@member> <minutes> [reason]`".
3. Buradan süreyi yazacağım alanın "minutes" olduğunu ve örnek olarak 10 verildiğini anladım. Süreyi dakika olarak yazdım.

**Sonuç: Kısmi.** Ölçü: "Susturma/zaman aşımı eylemini seçti, süreyi belirledi ve uygulandığını gösteren mesajı gördü." Eylemi buldum ve süreyi yazacağım alanı anladım; ama uygulandığını gösteren sonuç mesajı metinlerde geçmiyor, panelden ilerleme adımları da görünmüyor. O yüzden işin bittiğini doğrulayamadım.

**Takıldığım yerler:**

- Burada takıldım: panelde süre adımını göremedim çünkü önümdeki metinler panelin giriş ekranında bitiyor ama "Mute/Unmute" butonuna basınca ne çıkacağı yazmıyor. Panel yolunu yarım bıraktım.
- Burada takıldım: süre alanının yanında birim yazmıyor çünkü örnek sadece "`minutes:10`" diyor; Türkçe ekranda alanın adı İngilizce kalmış. 10 yazarsam 10 dakika mı, 10 saniye mi olduğunu örnekten çıkarmam gerekti. Açıkçası "minutes" kelimesini okuyabildiğim için ilerledim; okuyamayan bir moderatör süre yerine başka bir sayı yazabilir.
- Bir de aynı ekranda üç ayrı "sustur" işi yan yana duruyor: paneldeki "Mute/Unmute", komut listesindeki "`f.timeout`: Bir üyeyi belirtilen süre boyunca susturur" ve "`f.vmute`: Legacy prefix alias for `/ses mute`" — ses kanalında susturmak. Hangisinin süreli susturma olduğunu kısa açıklamalardan ayırmak zorunda kaldım.

Tahminim: komut yolunda süre alanına dakika yazarsam susturma uygulanır; ama birim etiketi ve sonuç mesajı metinlerde olmadığı için tahminle ilerledim.

**İyileştirme önerim:** Süre alanı şöyle görünsün: "Süre (dakika olarak): [ 10 ]" ve altında "En fazla 28 gün." Sonuç mesajı da: "✅ @üye 10 dakika susturuldu. Süre dolunca otomatik açılır; daha erken açmak için `/timeout untimeout`."

---

## P3-7 Yapılan işlemlerin kaydını görme

**Başlangıç varsayımı:** Bu hafta moderasyonda neler yapıldığını görmek istiyorum; kimin ne zaman uyarıldığını, atıldığını, susturulduğunu tek yerden görmek istiyorum.

**Adım adım izim:**

1. Komut listesinde kayıtları anlatan satırı aradım ve "`f.[modlogs|history|modlog]`: Legacy prefix alias for `/kayit liste`" satırını buldum. Kayıt sayfasında da "`kayit liste` - Sunucunun moderasyon işlem geçmişini listeler" yazıyor.
2. Kullanım satırına baktım: "`{prefix}kayit liste [@member] [limit]` • `/kayit liste user:@member limit:10`". Buradan belirli bir üyenin kaydına da bakabildiğimi, sayı sınırını da yazabildiğimi anladım.
3. "Bu hafta" dediği için tarih aralığı aradım; metinlerde tarih aralığı yazan bir alan yok, sadece sayı sınırı (limit) var.

**Sonuç: Kısmi.** Ölçü: "Mod-log/kayıt yüzeyine ulaştı ve kayıt listesini gördüğünü doğruladı." Yüzeye ve komutuna ulaştım; ama kayıt listesinin kendisi ve "bu hafta" diye daraltma yolu metinlerde geçmiyor. Son 10 kaydı sayıyla sınırlayabildim, bu haftayı seçemedim.

**Takıldığım yerler:**

- Burada takıldım: komutu bulmam kolay oldu çünkü listede "`f.[modlogs|history|modlog]`" kısayolları açıkça yazılmış; ama bu hafta filtresi yok çünkü kullanım satırında sadece üye ve limit var. "Bu haftakileri getir" diyemedim; tahminle limit sayısını büyütüp kendim ayıklamak zorunda kalacaktım.
- Burada takıldım: listede aynı açıklama iki yerde çıktı çünkü "`yetki liste` - Sunucunun moderasyon işlem geçmişini listeler" satırı da aynı işi anlatıyor. Kayıtları görmek için `kayit liste` mi `yetki liste` mi yazacağımı bir an karıştırdım; kayıt sayfasındaki "`kayit liste`" satırını seçtim çünkü kısayolları (modlogs/history) orada veriliyor.

Tahminim: komutu çalıştırırsam geçmiş işlemler listelenir; ama listenin içeriği, tarihler, "kayıt yok" yazısı metinlerde yok, o yüzden doğrulamayı tahminle yaptım.

**İyileştirme önerim:** Liste ekranının başında şöyle yazsın: "Son 10 moderasyon işlemi:" ve her satırda tarih, işlemi yapan, işlem ve üye görünsün. Ayrıca "`/kayit liste` komutunda 'bu hafta' gibi bir dönem seçeneği" olsun ya da en azından "Son 50 kaydı görmek için limit:50 yaz" diye ipucu verilsin. `yetki liste` satırındaki aynı açıklamanın karışıklığı da giderilsin; her komutun açıklaması kendi işini anlatsın.

---

## Genel izlenimim

Paneli açmak ve toplu silmeyi, susturmayı, geçmişi bulmak kolaydı; komut listesi sayfaları bana yolu gösterdi. En çok iki yerde duraksadım: Uyarı vermek (panelde butonu yok, komutun kullanım sayfası boş) ve yetki hatası aldığımda ne yapacağımı bilmemek (hata metni yetki adını söylüyor ama o yetkinin kimde olduğunu ve nasıl isteyeceğimi söylemiyor). Bir de ekran metinlerinde İngilizce kalan yerler dikkatimi çekti: "List a member's warnings.", "No description.", süre alanındaki "minutes", paneldeki "Mute/Unmute" butonu. Bunlar işi bitirmedi ama her seferinde iki kez okumama yol açtı.
