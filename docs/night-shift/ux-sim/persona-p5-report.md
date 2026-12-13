# P5 Persona Raporu — Etkinlik Yöneticisi (TR, güç kullanıcısı)

Ben P5'im: çekiliş, özel ses odası, form ve seviye ödülü ayarlayan etkinlik yöneticisi.
Adımları tek tek okumuyorum, tarıyorum. Bu rapor boyunca yalnız iki şeye baktım:
`SURFACE-tr.md` (botun bana görünen yüzünün metinleri) ve görevlerim (`PERSONAS.md` P5 bölümü).
Başka hiçbir şeye bakmadım; gördüğüm metinlerin hepsini alıntıladım.

## Ortak başlangıç varsayımlarım

- Türkçe bir sunucudayım. Örnek sunucu şöyle anlatılıyor: "Örnek sunucu: kanallar #genel, #duyurular, #mod-log; roller Kurucu, Moderatör, Üye."
- Etkinlik yöneticisi olarak komut yazma yetkim var; eğik çizgili komutları biliyorum ve yardımı tarayarak ilerliyorum.
- Çekiliş için #duyurular kanalını, öneriler için bir #öneriler kanalı olduğunu varsayıyorum. Bunlar benim varsayımım, bot söylemiyor.
- Önemli bir not: Önümdeki metinlerde çalıştırma sonuçları hiç yok. "başlatıldı / oluşturuldu / kaydedildi / kazanan" gibi onay ve sonuç metinlerini snapshot'ın tamamında aradım, bulamadım. Yani bir işi doğru komutla başlatabildiğim yerlerde bile "bittiğini göreyim" kısmını metinden doğrulayamıyorum. Puanlarım bunu yansıtıyor; gerçek kullanımda belki hepsi sorunsuzdur, ama elimdeki metinlerden bunu söyleyemem.

Puanlama: Tamamlandı = 2, Kısmi = 1, Başarısız = 0 (RUBRIC). Toplamım yazının sonunda.

---

## P5-1 Çekiliş başlatma

**Görevim:** "Hafta sonu için bir çekiliş başlatmak istiyorum; ödülü ve süresini de belirlemek istiyorum."

**Başlangıç durumu varsayımı:** #duyurular kanalındayım, çekilişi oradan başlatmak istiyorum.

**Adım adım izim:**

1. Yardım menüsünü açıp kategorilere baktım. Açılışta kategoriler şöyle sıralı: "🎉 Genel Araçlar — 11 commands in Genel Araçlar." Çekilişin formlarda değil genel araçlarda olduğunu gördüm.
2. Genel Araçlar sayfasında şu satırı seçtim: "`f.[giveawaypanel|cekilispanel]`: Çekiliş başlatma panelini açar (buton -> form -> onay)." Seçme nedenim: "buton -> form -> onay" akışı, istediğim gibi önümde bir form açılacağını söylüyor.
3. **Burada takıldım:** Paneli açsam içinin nasıl görüneceğini metinden bilmiyorum. Panelin iç ekranı, hangi alanların hangi sırada geleceği, ödül ve süre alanlarının etiketleri elimdeki metinlerde yok. Yardımın detay sayfasına döndüm.
4. Detayda doğrudan yolu gördüm: "`giveaway start` - Starts a giveaway in the current channel." ve "`{prefix}giveaway start <duration> <prize>` • `/giveaway start duration:<10m> prize:<Prize>`". Süre ve ödül alanları burada açık yazdığı için bu yolu kullandım; kazanan sayısını da istersem ekleyebildiğimi gördüm: "`/giveaway start [duration] [prize] [winners_count]`".
5. Komutu ödül ve süreyle yazdım. Çekilişin başladığını söyleyen bir onay metni ya da oluşan çekiliş mesajının örneği metinlerde yok; "başladı mı" kısmını doğrulayamadım.

**Sonuç — Kısmi (1/2):**
Görev kaydı: Adımlar: 4 (optimal: 2) — sapma: 2 | Yanlış yol: 1 (panel yolu; içi görünmediği için geri döndüm) | 0 bilgiyle: Kısmen — panelin içi ve bitiş onayı metinlerde yok, ama doğrudan komutun alanları açık yazıyor.

**Takılma noktalarım:**

- "Burada takıldım: panelin içini göremiyorum, çünkü metin yalnız 'buton -> form -> onay' diyor ama hangi alanda ödülü, hangi alanda süreyi ne yazacağımı söylemiyor."
- "Burada takıldım: komutu yazdım ama çekilişin başladığını söyleyen bir yazı göremiyorum; metinlerde böyle bir onay yok."

**İyileştirme önerim:** Panel yolu kalacaksa form alanlarının etiketleri yardımda görünmeli: "Ödül: (örn. 1 ay Nitro) — Süre: (örn. 2 gün, 5 saat) — Kazanan sayısı:". Komut çalışınca da şöyle bir yazı beklerim: "🎉 Çekiliş başlatıldı! Ödül: ..., bitiş: ... Katılmak için mesajdaki 🎉 emojisine dokun." Çekiliş mesajının kendisinin örneği de yardımda dursa, ne oluşacağını bilirdim.

---

## P5-2 Özel ses odası kurma

**Görevim:** "Herkesin girip kendine özel ses odası kurabildiği kalıcı özel ses odası düzenini kurmak istiyorum."

**Başlangıç durumu varsayımı:** Sunucuda henüz özel ses odası düzeni yok; üyelerin girip kendi odasını açacağı bir ana kanal istiyorum.

**Adım adım izim:**

1. Doğrudan kullanım satırını gördüğüm komutu yazdım: "`{prefix}room-setup` • `/oda-kurulum`". Seçme nedenim: yardımın "Özel Ses Odaları" kategorisinde tek komut var: "`f.[room-setup|oda|oda-kurulum]`: Set up the private voice room system." Ayrıca tur metninde de aynı komut "— Özel ses odası sistemini kurar" diye geçiyor.
2. Detay açıklaması İngilizce: "Quick setup creates the category and hub channel; an existing voice channel can be configured too." Buradan "hızlı kurulum bir kategori ve ana kanal oluşturur" kısmını anlıyorum ama devamında ne yapacağım, hangi düğmeye basacağım, bir kanal seçmem gerekip gerekmediği metinde yok.
3. **Burada takıldım:** Kurulum mu yapıyorum, yoksa hazır bir ses kanalını mı bu düzene bağlıyorum, ikisini ayıramıyorum. "an existing voice channel can be configured too" cümlesi ikinci bir yol olduğunu söylüyor ama hangisini ne zaman seçeceğimi söylemiyor.
4. Kurulum ana menüsünde de aynı işi gördüm: "🎙️ Özel Ses Odaları — Kullanıcı ses odası oluşturma sistemi". Yani kurulumun birden çok kapısı var; metin hangisinin kalıcı düzen için doğru kapı olduğunu ayırmıyor.
5. Bitiş onayı metinlerde yok. Düzenin kurulduğunu söyleyen bir yazı göremedim.

**Sonuç — Kısmi (1/2):**
Görev kaydı: Adımlar: 1 (optimal: 1) — sapma: 0 | Yanlış yol: 0 | 0 bilgiyle: Kısmen — komut ve "hızlı kurulum" fikri var, ama adımlar, kanal seçimi ve bitiş onayı yok.

**Takılma noktalarım:**

- "Burada takıldım: açıklama İngilizce ve neyin ne zaman seçileceğini söylemiyor; 'hızlı kurulum' mu yapmalıyım, yoksa bir ses kanalını mı seçmeliyim bilemiyorum."
- "Burada takıldım: kurulumun bittiğini söyleyen bir yazı görmeyi beklerdim, metinlerde yok."

**İyileştirme önerim:** Türkçe ve tek cümlelik açıklama beklerim: "Hızlı kurulum: bir kategori ve '🎙️ oda kur' kanalı açılır. Üye bu kanala girince kendine özel bir oda oluşur; işi bitince oda kapanır." Bitişte de: "✅ Özel ses odaları hazır! Üyeler <#oda-kur> kanalına girerek kendi odalarını açabilir." Hazır bir kanalı bağlama yolunun ne zaman kullanılacağı da bir cümleyle yazılmalı.

---

## P5-3 Form oluşturma

**Görevim:** "Üyelerin dolduracağı bir başvuru/katılım formu oluşturmak istiyorum; içine en az bir soru eklemek istiyorum."

**Başlangıç durumu varsayımı:** Hafta sonu etkinliği için katılım formu istiyorum; sorularım hazır.

**Adım adım izim:**

1. Yardımda "📝 Başvuru ve Formlar — 5 commands in Başvuru ve Formlar" kategorisini seçtim.
2. İlk satırı seçtim: "`f.[form|basvuru|app]`: Opens the form system setup panel." Nedeni: kurulum paneli arıyorum.
3. **Burada takıldım:** Panelin giriş metinlerinde "Formu Doldur", "Onayla", "Reddet" düğmeleri var ama "form oluştur" ya da "soru ekle" diye bir düğme görmüyorum. Panel kapısından yeni form açılmıyor gibi görünüyor.
4. Formun detayına baktım ve çelişkili iki yazıyla karşılaştım. Grup listesinde: "`form olustur` - Sunucuda yeni bir metin kanalı oluşturur". Detayında ise: "**📝 olustur 📝** Creates a new custom form." Biri "metin kanalı oluşturur", öbürü "yeni özel form oluşturur" diyor.
5. Detaydaki kullanım satırını kullandım: "`/form olustur form_id:<id> baslik:<title> form_turu:<type> soru_1:<question>`" ve sıralama: "`/form olustur <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`".
6. **Burada takıldım:** "form_id"ye ne yazacağım belli değil (kısa bir ad mı, sayı mı?) ve "form_turu"nun hangi değerleri alabildiği metinde yok. Soru_1 alanına sorumu yazdım; ikinci soruyu da ekleyebildiğimi gördüm ama eklediğimi doğrulayan bir geri bildirim metni yok.
7. Formu bitirdiğimi söyleyen bir kapanış yazısı metinlerde yok. Formun üyelere nasıl sunulacağı (hangi kanala hangi mesajla) da adım adım yazmıyor; yalnız "Posts the form trigger message to the channel" gibi bir satır var.

**Sonuç — Kısmi (1/2):**
Görev kaydı: Adımlar: 4 (optimal: 2) — sapma: 2 | Yanlış yol: 1 (kurulum paneli kapısı; oluşturma düğmesi görünmediği için geri döndüm) | 0 bilgiyle: Kısmen — komut sözdizimi ve soru alanı var, ama form adı biçimi, form türü seçenekleri ve bitiş onayı yok.

**Takılma noktalarım:**

- "Burada takıldım: aynı komut bir yerde 'metin kanalı oluşturur', öbür yerde 'özel form oluşturur' yazıyor; hangisine inanacağımı bilemedim."
- "Burada takıldım: form_id ve form_turu alanlarını neyle dolduracağım yazmıyor."
- "Burada takıldım: soruyu yazdım ama kaydedildiğini gösteren bir yazı görmedim; iki kere yazmak isteyebilirim."

**İyileştirme önerim:** Çelişkili satır düzeltilmeli. Yardımda şöyle yazmasını beklerim: "form_id: formun kısa adı (örn. etkinlik-basvuru) — form_turu: başvuru / katılım / öneri — soru_1: ilk soru." Soru ekledikçe "✔ Soru eklendi: 'Kaç kişi geleceksiniz?'" geri bildirimi ve en sonda "Form hazır. Üyelerin görmesi için /form mesaj <form adı> komutuyla mesajı kanala gönderin." kapanışı beklerim.

---

## P5-4 Seviye ödül rolü belirleme

**Görevim:** "Belirli bir seviyeye ulaşan üyeye ödül olarak bir rol verilmesini ayarlamak istiyorum."

**Başlangıç durumu varsayımı:** 5. seviyeye Hediye Rolü gibi bir ödül rolü bağlamak istiyorum.

**Adım adım izim:**

1. İki kapı gördüm. Kurulum ana menüsünde: "📈 Seviye Sistemi — XP ve rol ödül sistemi". Yardımın Gelişim ve Ekonomi sayfasında da: "`f.level`: Open the setup panel for admins; the member rank panel for regular members." Rol ödülü işinin seviye tarafında olduğunu anladım.
2. Seviye grubunun detayında satırı gördüm: "`level reward_add` - Defines a role reward for a level." Seçme nedenim: tam istediğim işi söylüyor.
3. Kullanım satırını kullandım: "`{prefix}level reward_add <seviye> <@rol>` • `/level reward_add seviye:<seviye> rol:<@rol>`". Seviye ve rol alanları açık yazıyor.
4. **Burada takıldım:** Alt komut adı İngilizce ("reward_add", "Defines a role reward for a level") ama alan adları Türkçe ("seviye", "rol"). İkisini aynı satırda görünce komutu doğru mu yazıyorum diye bir duraksadım.
5. Rol listesinde botun o rolü verip veremeyeceğine dair bir uyarı aradım; metinlerde böyle bir yazı görmedim. Botun rolü benim rollerimin altında kalırsa ne olur, yazmıyor.
6. Kaydın alındığını gösteren bir onay metni metinlerde yok.

**Sonuç — Kısmi (1/2):**
Görev kaydı: Adımlar: 2 (optimal: 2) — sapma: 0 | Yanlış yol: 0 | 0 bilgiyle: Kısmen — komut ve alanlar net, ama onay yazısı ve rol uyarısı yok.

**Takılma noktalarım:**

- "Burada takıldım: komut adı İngilizce, alan adları Türkçe; doğru mu yazıyorum emin olamadım."
- "Burada takıldım: seçtiğim rol botun verebileceği bir rol mü, metinde bir uyarı ya da bilgi görmeyi beklerdim."
- "Burada takıldım: kaydın alındığını gösteren bir yazı görmedim."

**İyileştirme önerim:** Komut çalışınca şöyle bir onay beklerim: "✔ 5. seviyeye ulaşanlara @Hediye Rolü verilecek olarak kaydedildi." Rol botun veremeyeceği bir yerdeyse de aynı anda uyarmalı: "⚠️ @Rol, botun rolünden yukarıda; bu rol verilemez. Daha alttaki bir rol seçin." Açıklamanın da Türkçe "Bir seviyeye rol ödülü tanımlar" demesini beklerim.

---

## P5-5 Çekilişi erken bitirme

**Görevim:** "Başlatılmış bir çekilişi süresinden önce bitirip kazananı açıklamak istiyorum."

**Başlangıç durumu varsayımı:** P5-1'de başlattığım çekiliş #duyurular kanalında yayında ve erken bitirmek istiyorum.

**Adım adım izim:**

1. Önce hangi çekilişlerin yayında olduğunu görmek istedim: "`giveaway list` - Lists the active giveaways on this server." ve "`{prefix}giveaway list` • `/giveaway list`". Komutu yazdım.
2. **Burada takıldım:** Listenin çıktısının nasıl göründüğünü metinler söylemiyor. Çekilişin mesaj numarasını (id) listeden mi, çekiliş mesajının kendisinden mi alacağım belli değil.
3. Bitirme komutuna baktım: "**🎉 end 🎉** Ends an active giveaway early." ve "`{prefix}giveaway end <message_id>` • `/giveaway end message_id:<id>`". Adım adım okunuşu "message_id" zorunlu gösteriyor.
4. **Burada takıldım:** Aynı komutun eğik çizgili özeti "`/giveaway end [message_id]`" diye köşeli parantezle yazıyor. Köşeli parantez genelde "istersen" demek; hangisi doğru bilemiyorum. Çekiliş mesajının üzerinde "Bitir" gibi bir düğme de aradım, metinlerde görmedim; erken bitirmenin mesajdan mı, komuttan mı yapılacağını metin söylemiyor.
5. Mesaj numarasını çekiliş mesajından alıp bitirme komutunu yazdım. Onay adımı gerekip gerekmediği ve kazananın açıklandığını gösteren sonuç mesajı metinlerde yok.

**Sonuç — Kısmi (1/2):**
Görev kaydı: Adımlar: 3 (optimal: 2) — sapma: 1 | Yanlış yol: 0 | 0 bilgiyle: Kısmen — bitirme komutu ve listeleme var, ama mesaj numarasının kaynağı, zorunlu/isteğe bağlı ayrımı ve sonuç mesajı belirsiz.

**Takılma noktalarım:**

- "Burada takıldım: mesaj numarasını nereden alacağım yazmıyor; liste mi gösterecek, mesajın kendisinden mi bakacağım bilemedim."
- "Burada takıldım: bir satırda mesaj numarası zorunlu görünüyor, öbüründe isteğe bağlı; hangisi doğru bilemedim."
- "Burada takıldım: kazananın açıklandığını gösteren bir sonuç yazısı görmeyi beklerdim, metinlerde yok."

**İyileştirme önerim:** Liste çıktısında çekilişin mesajına bağlantı ve numarası birlikte görünmeli: "1) Ödül: ... — Bitiş: ... — Mesaj: #duyurular (numara: ...)". Bitirme komutu numarasız da çalışacaksa metin "aktif çekilişi seçin" demeli. Sonuç olarak da: "🎉 Çekiliş bitirildi! Ödül: ... Kazanan: @... Tebrikler!" yazısıyla aynı mesajda kazananın ilan edilmesini beklerim.

---

## P5-6 Öneri toplama düzenini kurma

**Görevim:** "Üyelerin öneri bırakabildiği bir düzen kurmak istiyorum; önerilerin gideceği yeri belirlemek istiyorum."

**Başlangıç durumu varsayımı:** #öneriler adında bir kanal açtığımı varsayıyorum; önerilerin oraya gitmesini istiyorum.

**Adım adım izim:**

1. İki kapı gördüm. Kurulum ana menüsünde: "💡 Öneri Sistemi — Öneri alma ve oylama sistemi". Yardımda da: "`f.[suggest|oneri]`: Öneri sistemi: panel, kanal ayarı ve öneri inceleme komutları".
2. **Burada takıldım:** Aynı grubun detayı çıplak kullanım için iki iş söylüyor: "Submits a suggestion to the server (prefix) or opens the setup panel." Yani önekle yazarsam öneri gönderir, eğik çizgiyle yazarsam seçeneklerim "panel" açarmış gibi duruyor ama hangi durumda hangisi olacağını metin net ayırmıyor.
3. İnceleme panelini kurulum sanmamak için etiketine baktım: "`f.[oneripanel|suggestpanel]`: Bekleyen önerileri Select ile listeleyip onaylama/reddetme/değerlendirme paneli açar". Bu, kurulum değil gelen önerileri inceleme paneli; onu atladım.
4. Kanal ayarı satırını seçtim: "`suggest channel` - Sets the server's suggestion channel." ve "`{prefix}suggest channel <#kanal>` • `/suggest channel channel:#kanal`". Kanal alanının açık yazması nedeniyle bu yolu kullandım.
5. Düzenin aktif olduğunu söyleyen bir onay metni metinlerde yok.

**Sonuç — Kısmi (1/2):**
Görev kaydı: Adımlar: 1 (optimal: 1) — sapma: 0 | Yanlış yol: 0 | 0 bilgiyle: Kısmen — kanal ayarı komutu net, ama çıplak komutun ne yaptığı belirsiz ve aktiflik onayı yok.

**Takılma noktalarım:**

- "Burada takıldım: aynı komut bazen öneri gönderiyor, bazen panel açıyor gibi yazıyor; hangisinin ne zaman olduğunu metin net söylemiyor."
- "Burada takıldım: kanal ayarını yaptım ama düzenin aktif olduğunu gösteren bir yazı görmedim."

**İyileştirme önerim:** Grup açıklamasında tek cümleyle ayrım beklerim: "Öneri göndermek için /suggest send; kanal ayarlamak için /suggest channel <#kanal>." Ayar sonrası da: "✔ Öneriler artık <#öneriler> kanalına gönderilecek. Üyeler /suggest send ile öneri bırakabilir." İnceleme panelinin adında da "önerileri incele" demesi, kurulumla karışmasını önler.

---

## P5-7 En aktif üyeleri listeleme

**Görevim:** "Etkinlik ödülü için en aktif üyeleri listelemek istiyorum."

**Başlangıç durumu varsayımı:** Ödül için bir sıralama istiyorum; "en aktif"ten kastımın seviye mi, seste geçirilen süre mi olduğunu kendim de netleştirmedim.

**Adım adım izim:**

1. Yardımın Gelişim ve Ekonomi sayfasında sıralama işini yapan satırı gördüm ve seçtim: "`f.leaderboard`: Sunucunun en zengin üyelerini listeler."
2. **Burada takıldım:** Satır "en zengin üyeleri" diyor. Ben "en aktif" arıyorum, para sıralaması işime yaramaz. Aynı komut adının bir başka yerde ne dediğine baktım.
3. Komutun detayında bambaşka bir şey yazıyor: "`leaderboard voice` - Show the voice-time leaderboard." ve "`leaderboard xp` - Show the XP leaderboard." Yani aynı ad bir yerde para tablosu, bir yerde ses süresi ve seviye (XP) tablosu.
4. Tur metninde de üçüncü bir anlatım gördüm: "- `/leaderboard`: Sunucunun XP liderlik tablosu." Şimdi aynı komut için üç ayrı açıklama var: para, XP, ses süresi.
5. "En aktif" için seviye tablosunu seçtim: "`/leaderboard xp`". Ama metinlerde tablonun kendisinin örneği yok — isimler, sıralar, puanlar hiç görünmüyor. Listedeki ilk üyeleri söyleyemiyorum çünkü önümde liste yok.

**Sonuç — Başarısız (0/2):**
Görev kaydı: Adımlar: 3 (optimal: 1) — sapma: 2 | Yanlış yol: 1 (para sıralaması satırı; "en aktif" için yanlış tabla) | 0 bilgiyle: Kısmen — `/leaderboard xp` komutu metinde var, ama hangi tablonun "en aktif" sayılacağı belirsiz ve tablo çıktısının örneği yok.

**Takılma noktalarım:**

- "Burada takıldım: 'leaderboard' bir yerde en zenginleri, bir yerde XP tablosunu, bir yerde ses süresi tablosunu gösteriyor; en aktif için hangisi doğru bilemedim."
- "Burada takıldım: tabloyu açsam bile ilk üyeleri söyleyebileceğim bir çıktı örneğini metinlerde hiç görmedim."

**İyileştirme önerim:** Aynı ad üç işte kullanılmamalı ya da her yerde aynı etiketle anılmalı. Para tablosu "para sıralaması", seviye tablosu "seviye sıralaması (XP)", ses tablosu "ses süresi sıralaması" diye ayrı ayrı yazılmalı; turdaki satır da detay sayfasıyla aynı şeyi söylemeli. "En aktif" isteğine cevap olarak da botun önce sormasını beklerim: "Hangi sıralamayı istersiniz: seviye (XP) mi, ses süresi mi, mesaj sayısı mı?" Ve tablo çıktısında sıra numarası, isim ve puan birlikte görünmeli.

---

## Toplu sonuç

| Görev | Puan | Adım (optimal) | Yanlış yol | 0 bilgiyle |
|---|---|---|---|---|
| P5-1 Çekiliş başlatma | 1 Kısmi | 4 (2) | 1 | Kısmen |
| P5-2 Özel ses odası kurma | 1 Kısmi | 1 (1) | 0 | Kısmen |
| P5-3 Form oluşturma | 1 Kısmi | 4 (2) | 1 | Kısmen |
| P5-4 Seviye ödül rolü | 1 Kısmi | 2 (2) | 0 | Kısmen |
| P5-5 Çekilişi erken bitirme | 1 Kısmi | 3 (2) | 0 | Kısmen |
| P5-6 Öneri toplama düzeni | 1 Kısmi | 1 (1) | 0 | Kısmen |
| P5-7 En aktif üyeler | 0 Başarısız | 3 (1) | 1 | Kısmen |

Toplam: **6 / 14 = %43.** Rubriğin eşiklerine göre bu, "persona yüzeyi 0 bilgiyle kullanamıyor" bandında (< %60). Ama dürüst bir düzeltmeyle söyleyeyim: puanlarımın çoğu, işi başlatamamaktan değil, **bitişini metinden doğrulayamamaktan** kırıldı. Önümdeki metinlerde hiçbir çalıştırma sonucunun (onay yazısı, panel içi ekran, kazanan mesajı, tablo çıktısı) örneği yok. Gerçek botta bunlar kusursuz olabilir; elimdeki metinler bunu ne doğruluyor ne yalanlıyor. Bunu bir "yüzey eksikliği" olarak ayrıca işaretliyorum: görevlerin hiçbiri 0 bilgiyle tam doğrulanamadı.

Bunun dışında, metinlerin kendisinden kaynaklanan takılmalarım şunlar:

1. **Çelişkili açıklamalar:** `form olustur` bir yerde metin kanalı, bir yerde form oluşturuyor yazıyor. `leaderboard` üç yerde üç ayrı sıralamayı anlatıyor. `giveaway end` mesaj numarasını bir yerde zorunlu, bir yerde köşeli parantezle (isteğe bağlı gibi) yazıyor.
2. **İngilizce açıklamalar:** Türkçe sunucuda yardımın açılışı ve çekiliş, form, seviye, öneri, ses odası detaylarının çoğu İngilizce cümlelerle anlatılıyor ("Opens the giveaway start panel (button -> form -> confirm).", "Defines a role reward for a level."). Komut adlarını bile bu İngilizce satırlardan buluyorum.
3. **Panel içleri görünmüyor:** "panel" denen yerlerin yalnız giriş yazıları var; içinde hangi düğme, hangi alan, hangi sırada hiçbirini göremiyorum. Güç kullanıcısı olarak tararken en çok burada duraksadım.
4. **Bitiş yazısı beklentisi:** Her işte "bitti mi, kaydedildi mi, aktif mi" diye bakıyorum ve hiçbirinde karşılığını görmüyorum. Tek bir onay cümlesi kalıbı ("✔ ... olarak kaydedildi / hazır / başlatıldı") bütün bu görevleri tek seferde tamamlardı.

En çok takıldığım üç yer: P5-7'deki üç anlamlı sıralama adı, P5-3'teki çelişkili form açıklaması ve P5-1'deki içi görünmeyen panel. Öncelik sırası istersem: önce bu üç çelişki/belirsizlik düzeltilmeli, sonra her göreve tek cümlelik bitiş onayı eklenmeli.
