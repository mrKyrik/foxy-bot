# EMU-P5 Raporu — Etkinlik Yöneticisi, canlı emulator oturumu (sıfır bilgi)

- Oturum: `emu-5`, persona_id=`p5`, locale=`tr`, sunucu `http://127.0.0.1:8799` (Example Community)
- Başlangıç bilgim: yalnızca bir Discord sunucusunda `f.help` ve `f.tur` olduğunu ve botun Discord botu olduğunu biliyorum. Kaynak kod okumadım; kararlarımın hepsi STATE'te gördüğüm metin/buton/select id'lerinden.
- Aksiyon sayısı: transcript'teki turlarla sayıldı (aşağıda EKLENTİ). 12 koşulu fazlasıyla aşıldı.
- Atanan senaryolar (yönetici eşlemesi): G3, G4, G5, G6, G7, G8, G9, G14

## Adım adım düşünce günlüğü (alıntılarla)

1. **Açılış:** STATE hint'i `f.help, f.tur, f.ping, f.modpanel deneyin` diyor. Bildiğim iki komuttan önce `f.tur` seçtim: "Korkmana gerek yok: aşağıdaki butonlardan bir kategori seç... sonra **Örnekle Dene** ile güvenli bir örneğe bak."
2. **G3 ekonomi:** Turda `Ekonomi` butonuna bastım. Tur bana `/daily`, `/wallet` diyor ama ben sadece `f.` biliyorum; yine de aynı adı `f.daily` / `f.wallet` olarak denedim — ikisi de çalıştı ama yanıtları yalnızca açıklama: `Günlük ödülünüzü alır.` / `Cüzdan ve banka bakiyesini gösterir.` (tutar/bakiye görmedim).
3. **Dükkân keşfi:** `f.help` → select `Gelişim ve Ekonomi` → listede `f.[econpanel|marketpanel|pazar]` = "Butonlu ekonomi panelini açar (eşya al/sat)". `f.pazar` yazdım, panel açıldı: "Eşya almak için **Satın Al**... eşya seçimi, adedi ve onay adımı panelden yapılır."
4. **Satın alma:** `Satın Al` → select'ten fiyatlar görünmediği için en ucuz olacağını tahmin ettiğim `Wheat Seeds 🌾=wheat_seeds` seçtim → onay: "**Wheat Seeds 🌾** — `50` coin karşılığında alınacak. Onaylıyor musunuz?" → `Onayla` bastım. Sonra `f.inv`: "Çanta boş." Transcript'te bu turun `act hatasi -> AttributeError("'NoneType' object has no attribute 'rowcount'")` olduğu sonradan göründü; ekranda bana hiçbir hata/onay mesajı gelmedi.
5. **G4 para gönderme:** `f.help pay` → `f.[pay|give] [kullanici] [miktar]`. `f.pay` (parametresiz) → "❌ Eksik Parametre / Kullanım: `/pay kullanici:@üye miktar:<sayı>`". `f.pay @uye -5` → aynı genel hata. `f.pay uye 10` → yalnızca "Başka bir üyeye para gönderir." `f.pay uye abc` → yine aynı "Eksik Parametre".
6. **G5 ses odası:** `f.help` kategorilerinde ses bulamadım (Genel Araçlar ve Yönetim sayfalarını gezdim). `f.help ses` → "Ses kanali komutlarini yonetir". `f.help oda` → "Özel ses odası sistemini kurar" `f.[room-setup|oda|oda-kurulum]`. `f.oda` paneli açtı: "💾 Kaydet ilk anda pasiftir; yukarıdan seçimlerinizi yapınca açılır." `Hızlı Kurulum`a bastım → "Bu paneli kullanma yetkiniz yok."
7. **G6 çekiliş:** `f.help cekilis` → yalnızca `giveaway list` alt komutu görünüyor. `f.giveaway list` ve `f.cekilis` ikisi de "Çekiliş Sistemi Kurulumu" panelini açtı (liste değil!): "Hızlı başlatmak için: `/giveaway start sure:<10m> odul:<Ödül>`". `🎉 Çekiliş Başlat` → "❌ Yetkisiz / Çekiliş başlatmak için yetkiniz yok." `f.giveaway start sure:10m odul:Nitro` → argümanlar yoksayılıp aynı panel tekrar açıldı.
8. **G7 ticket:** `f.help ticket` → "Opens the support ticket setup panel." (İngilizce). `f.ticket` → kurulum paneli. `Destek Paneli Gönder` ve `Hızlı Kurulum` → ikisi de "Bu paneli kullanma yetkiniz yok."
9. **Karşılaştırma (kazara keşif):** Hint'teki `f.modpanel`'i denedim → "Bu komutu kullanabilmek için şu yetki(ler) gerekiyor: `Üyeleri Zaman Aşımına Uğrat`. ... sunucu yöneticisinden isteyebilirsin." Yani bot gereken yetkiyi söyleyebiliyor; kurulum panelleri söylemiyor.
10. **G8 form:** `f.help form` → "Form sisteminin kurulum panelini açar." `f.form` → "✨ Hızlı Kurulum / 🛠️ Özel Form Oluştur". `Özel Form Oluştur` → "Bu paneli kullanma yetkiniz yok."
11. **G9 öneri:** `f.help` Genel Araçlar listesinde: "`f.[suggest|oneri] [text]` = Öneri sistemi... Metinle yazarsan önerin gönderilir". `f.oneri Hafta sonu etkinlikleri artsin` → "Öneri göndermek için metni komutla birlikte yazın. Komut = `f.suggest <öneriniz>`". Talimatı aynen uyguladım: `f.suggest Hafta sonu etkinlikleri artsin` → aynı "Kullanım" mesajı. Kısır döngü.
12. **G14 XP/ödül rolü:** `f.help rank` → "Bir üyenin seviye kartını gösterir"; `f.rank` → yalnızca aynı açıklama (kart/XP görmedim). `f.help seviye` → `No command called "seviye" found.` (İngilizce hata). `f.help setup` → setup paneli; `f.setup` → "şu yetki(ler) gerekiyor: `Yönetici`".

## Senaryo sonuçları

### G3 İlk para / dükkân — Kısmi
- Akış: tur → `f.daily`, `f.wallet`, yardım → `f.pazar` → Satın Al → eşya select → Onayla.
- Takılma (alıntı): onay sonrası sessizlik; `f.inv` → "Çanta boş. `/market` üzerinden eşya alabilirsiniz." Transcript: `act hatasi -> AttributeError("'NoneType' object has no attribute 'rowcount'")`. Ayrıca daily/wallet yanıtlarında tutar yok ("Günlük ödülünüzü alır." oktası bilgi vermiyor), eşya select'inde fiyat yok.
- 0 bilgiyle çalışır mıydı? **Kısmen.** Panel yolu yardım üzerinden bulunabiliyor; ama satın alma bitti mi bilinmiyor, bakiye/tutar hiç görünmüyor.
- Beklenen: Onay sonrası "X alındı, kalan bakiye Y" mesajı; günlükte "+Z coin" ve bakiyede gerçek tutar.

### G4 Para gönderme — Kısmi
- Takılma (alıntı): yanlış her şeyde aynı hata: "❌ Eksik Parametre / Kullanım: `/pay kullanici:@üye miktar:<sayı>`" — `-5` de, `abc` de, `@uye` de aynı. Hangi alanın yanlış olduğunu söylemiyor; başarılı görünen `f.pay uye 10` sonrası da onay/bakiye mesajı yok, sadece açıklama embed'i.
- 0 bilgiyle çalışır mıydı? **Kısmen.** Sözdizimi hatadan öğreniliyor ama düzeltme nedeni ve gönderimin gerçekleşip gerçekleşmediği belirsiz.

### G5 Ses odası tüm özellikler — Başarısız (yetki duvarı)
- Takılma (alıntı): panel açılıyor ama `✨ Hızlı Kurulum` → "Bu paneli kullanma yetkiniz yok." Hangi yetki/rol gerektiği, kime sorulacağı yok. Select'lerin seçenekleri de boş görünüyordu.
- 0 bilgiyle çalışır mıydı? **Hayır.** Kurulum yüzeyine ulaştım ama tek bir özellik (kilit/isim/davet) denemeden duvara çarptım; mesaj bana sonraki adımı vermiyor.
- Beklenen: yetki reddinde `f.modpanel`/`f.setup`'taki gibi gereken yetki + "yöneticinden iste" yönlendirmesi. (Karşılaştırma alıntıları adımlar 9 ve 12'de.)

### G6 Çekiliş — Başarısız (yetki duvarı + yanıltıcı liste)
- Takılma (alıntı): `f.giveaway list` liste yerine kurulum paneli açtı; yardım yalnızca `giveaway list` alt komutunu gösteriyor, başlatma yolu panelde gizli. Panelden başlat → "❌ Yetkisiz / Çekiliş başlatmak için yetkiniz yok." Prefixli hızlı başlatma argümanları (`sure:10m odul:Nitro`) yoksayılıp panel tekrar açılıyor.
- 0 bilgiyle çalışır mıydı? **Hayır.** Katılım/tepkı adımına hiç ulaşamadım.

### G7 Ticket — Başarısız (yetki duvarı)
- Takılma (alıntı): `f.ticket` açma paneli (kullanıcı paneli değil kurulum); `Destek Paneli Gönder` ve `Hızlı Kurulum` → "Bu paneli kullanma yetkiniz yok." Yardım metni İngilizce: "Opens the support ticket setup panel."
- 0 bilgiyle çalışır mıydı? **Hayır.** Destek talebi açma akışına (panel butonu) hiç ulaşamadım.

### G8 Form doldurma — Başarısız (yetki duvarı)
- Takılma (alıntı): `🛠️ Özel Form Oluştur` → "Bu paneli kullanma yetkiniz yok." Form oluşturma/doldurma adımlarının hiçbiri açılmadı.
- 0 bilgiyle çalışır mıydı? **Hayır.**

### G9 Öneri — Başarısız (kısır döngü)
- Takılma (alıntı): "Öneri göndermek için metni komutla birlikte yazın. Komut = `f.suggest <öneriniz>`" — metni komutla birlikte yazdığımda da aynı mesaj. Sebep (kanal kurulu değil vb.) söylenmiyor.
- 0 bilgiyle çalışır mıydı? **Hayır**, tam tersi: talimatı birebir izlemek döngü üretiyor.

### G14 XP ödül rolü — Başarısız/Kısmi (yüzey yok)
- Takılma (alıntı): `f.rank` yalnızca "Bir üyenin seviye kartını gösterir." (XP/seviye bilgisi yok); `f.help seviye` → `No command called "seviye" found.`; ödül rolü ayarı `f.setup`'ta ama → "şu yetki(ler) gerekiyor: `Yönetici`".
- 0 bilgiyle çalışır mıydı? **Hayır.** XP kazandığımı, rolün geldiğini gösteren hiçbir yüzey göremedim.

## Çapraz bulgular

1. **Yetki duvarı dili tutarsız (en büyük tema):** Kurulum panelleri (oda/ticket/form) ve çekiliş başlatma yalnızca "Bu paneli kullanma yetkiniz yok." / "Çekiliş başlatmak için yetkiniz yok." diyor. `f.modpanel` ve `f.setup` ise gereken yetkiyi + kime sorulacağını söylüyor ("sunucu yöneticisinden isteyebilirsin"). Sıfır bilgiyle ikinci dil çalışıyor, birinci çalışmıyor.
2. **Stub açıklaması = bilgi sanrısı:** `f.daily`, `f.wallet`, `f.pay uye 10`, `f.rank` yanıtları komutun tek satırlık açıklamasını basıyor; tutar/bakiye/kart/onay yok. Kullanıcı "oldu mu olmadı mı" bilemiyor.
3. **Satın alma onayı sessiz çöküyor:** Onayla sonrası mesaj yok, envanter boş; hata yalnız transcript'te (`rowcount` AttributeError). Ekrandaki kullanıcıya geri bildirim şart.
4. **Slash/prefix ikiliği:** Tur ve birçok mesaj `/komut` yazıyor; ben `f.` ile denedim, panel mesajındaki hızlı başlatma sözdizimi (`/giveaway start sure:<10m> odul:<Ödül>`) prefix'te argümanı yoksayıyor. İlk kez gelen kişi için hangi yazımın geçerli olduğu belirsiz.
5. **Yardım alt komutları gizliyor:** `giveaway` yardımında yalnızca `list` görünüyor; `list` de liste yerine panel açıyor. "Aktif Liste = `/giveaway list`" panel alanında yazıyor ama davranış başka.
6. **Öneri döngüsü:** Kullanım mesajı kendini tekrarlıyor; kurulu-değil durumu açıkça söylenmeli.

## Genel karar

0 bilgiyle (**sadece `f.help` + `f.tur`**) ekonomi paneline ve yardım gezinmesine ulaşılabiliyor; ancak 8 senaryonun 6'sı yetki/kısır-döngü/sessiz-hata duvarına çarpıyor. Bu persona-fixture'da yönetici yetkisi yoksa bot, "kimden ne isteyeceğimi" söylemediği sürece etkinlik yöneticisi görevleri sıfır bilgiyle **çalışmıyor**. En ucuz düzeltme: tüm kurulum/yetki retlerinde `f.modpanel`/`f.setup` dilini (gereken yetki + kime sorulacağı) kullanmak.

- Aksiyon sayısı (transcript turları, oturum açılışı hariç): 47

## EKLENTI — Transcript (emu-5)

```markdown
# Emulator transcript — emu-5

- Persona: `p5` (p5)
- Dil: `tr`
- Sunucu: Example Community

## Turlar

- **2026-12-13T12:00:01+00:00** `session acildi` -> persona=p5 locale=tr
- **2026-12-13T12:00:05+00:00** `message @ 2026-12-13T12:00:02+00:00` -> komut calisti; bot: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- **2026-12-13T12:00:08+00:00** `button @ 2026-12-13T12:00:06+00:00` -> bot: 💰 Ekonomi Komutları💰
- **2026-12-13T12:00:11+00:00** `button @ 2026-12-13T12:00:09+00:00` -> bot: ▶️ Örnekle Dene: 💰 Ekonomi
- **2026-12-13T12:00:15+00:00** `message @ 2026-12-13T12:00:12+00:00` -> stub embed (locale metni); bot: daily
- **2026-12-13T12:00:19+00:00** `message @ 2026-12-13T12:00:16+00:00` -> stub embed (locale metni); bot: wallet
- **2026-12-13T12:00:23+00:00** `message @ 2026-12-13T12:00:20+00:00` -> bot: ❓ Etkileşimli Yardım Merkezi ❓
- **2026-12-13T12:00:25+00:00** `select @ 2026-12-13T12:00:24+00:00` -> mesaj guncellendi: 💰 Gelişim ve Ekonomi 💰
- **2026-12-13T12:00:29+00:00** `message @ 2026-12-13T12:00:26+00:00` -> komut calisti; bot: ℹ️ Ekonomi Paneli
- **2026-12-13T12:00:32+00:00** `button @ 2026-12-13T12:00:30+00:00` -> bot: 🛒 Mağazadan bir eşya seçin:
- **2026-12-13T12:00:35+00:00** `select @ 2026-12-13T12:00:33+00:00` -> bot: ℹ️ Satın Alma Onayı
- **2026-12-13T12:00:37+00:00** `act hatasi` -> AttributeError("'NoneType' object has no attribute 'rowcount'")
- **2026-12-13T12:00:41+00:00** `message @ 2026-12-13T12:00:38+00:00` -> komut calisti; bot: • p5 Envanteri
- **2026-12-13T12:00:45+00:00** `message @ 2026-12-13T12:00:42+00:00` -> bot: 💰 pay 💰
- **2026-12-13T12:00:49+00:00** `message @ 2026-12-13T12:00:46+00:00` -> komut calisti; bot: ❌ Eksik Parametre
- **2026-12-13T12:00:53+00:00** `message @ 2026-12-13T12:00:50+00:00` -> komut calisti; bot: ❌ Eksik Parametre
- **2026-12-13T12:00:57+00:00** `message @ 2026-12-13T12:00:54+00:00` -> stub embed (locale metni); bot: pay
- **2026-12-13T12:01:01+00:00** `message @ 2026-12-13T12:00:58+00:00` -> komut calisti; bot: ❌ Eksik Parametre
- **2026-12-13T12:01:05+00:00** `message @ 2026-12-13T12:01:02+00:00` -> bot: ❓ Etkileşimli Yardım Merkezi ❓
- **2026-12-13T12:01:07+00:00** `select @ 2026-12-13T12:01:06+00:00` -> mesaj guncellendi: 🧭 Genel Araçlar 🧭
- **2026-12-13T12:01:09+00:00** `select @ 2026-12-13T12:01:08+00:00` -> mesaj guncellendi: ⚙️ Yönetim ve Ayarlar ⚙️
- **2026-12-13T12:01:11+00:00** `button @ 2026-12-13T12:01:10+00:00` -> mesaj guncellendi: ⚙️ Yönetim ve Ayarlar ⚙️
- **2026-12-13T12:01:15+00:00** `message @ 2026-12-13T12:01:12+00:00` -> bot: 🔨 SES 🔨
- **2026-12-13T12:01:19+00:00** `message @ 2026-12-13T12:01:16+00:00` -> bot: 🎙️ room-setup 🎙️
- **2026-12-13T12:01:23+00:00** `message @ 2026-12-13T12:01:20+00:00` -> komut calisti; bot: 🎙️ Özel Ses Odası Kurulumu
- **2026-12-13T12:01:26+00:00** `button @ 2026-12-13T12:01:24+00:00` -> bot: Bu paneli kullanma yetkiniz yok.
- **2026-12-13T12:01:30+00:00** `message @ 2026-12-13T12:01:27+00:00` -> bot: 🎉 GIVEAWAY 🎉
- **2026-12-13T12:01:34+00:00** `message @ 2026-12-13T12:01:31+00:00` -> bot: 🎉 GIVEAWAY 🎉
- **2026-12-13T12:01:38+00:00** `message @ 2026-12-13T12:01:35+00:00` -> komut calisti; bot: 🎉 Çekiliş Sistemi Kurulumu
- **2026-12-13T12:01:42+00:00** `message @ 2026-12-13T12:01:39+00:00` -> komut calisti; bot: 🎉 Çekiliş Sistemi Kurulumu
- **2026-12-13T12:01:45+00:00** `button @ 2026-12-13T12:01:43+00:00` -> bot: ❌ Yetkisiz
- **2026-12-13T12:01:49+00:00** `message @ 2026-12-13T12:01:46+00:00` -> komut calisti; bot: 🎉 Çekiliş Sistemi Kurulumu
- **2026-12-13T12:01:53+00:00** `message @ 2026-12-13T12:01:50+00:00` -> bot: 🎫 TICKET 🎫
- **2026-12-13T12:01:57+00:00** `message @ 2026-12-13T12:01:54+00:00` -> komut calisti; bot: 🎫 Ticket Sistemi Kurulumu
- **2026-12-13T12:02:00+00:00** `button @ 2026-12-13T12:01:58+00:00` -> bot: Bu paneli kullanma yetkiniz yok.
- **2026-12-13T12:02:03+00:00** `button @ 2026-12-13T12:02:01+00:00` -> bot: Bu paneli kullanma yetkiniz yok.
- **2026-12-13T12:02:07+00:00** `message @ 2026-12-13T12:02:04+00:00` -> bot: ❌ Yetki reddedildi
- **2026-12-13T12:02:11+00:00** `message @ 2026-12-13T12:02:08+00:00` -> bot: 📝 FORM 📝
- **2026-12-13T12:02:15+00:00** `message @ 2026-12-13T12:02:12+00:00` -> komut calisti; bot: 📝 Özel Form Sistemi
- **2026-12-13T12:02:18+00:00** `button @ 2026-12-13T12:02:16+00:00` -> bot: Bu paneli kullanma yetkiniz yok.
- **2026-12-13T12:02:22+00:00** `message @ 2026-12-13T12:02:19+00:00` -> komut calisti; bot: ℹ️ Kullanım
- **2026-12-13T12:02:26+00:00** `message @ 2026-12-13T12:02:23+00:00` -> komut calisti; bot: ℹ️ Kullanım
- **2026-12-13T12:02:30+00:00** `message @ 2026-12-13T12:02:27+00:00` -> komut calisti; bot: ℹ️ Kullanım
- **2026-12-13T12:02:34+00:00** `message @ 2026-12-13T12:02:31+00:00` -> bot: ⭐ rank ⭐
- **2026-12-13T12:02:38+00:00** `message @ 2026-12-13T12:02:35+00:00` -> stub embed (locale metni); bot: rank
- **2026-12-13T12:02:42+00:00** `message @ 2026-12-13T12:02:39+00:00` -> bot: No command called "seviye" found.
- **2026-12-13T12:02:46+00:00** `message @ 2026-12-13T12:02:43+00:00` -> bot: ⚙️ SETUP ⚙️
- **2026-12-13T12:02:50+00:00** `message @ 2026-12-13T12:02:47+00:00` -> bot: ❌ Yetki reddedildi

## Mesajlar

- `2026-12-13T12:00:03+00:00` **p5**: f.tur
- `2026-12-13T12:00:04+00:00` **Kumiho (bot)**: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- `2026-12-13T12:00:07+00:00` **Kumiho (bot)**: 💰 Ekonomi Komutları💰
- `2026-12-13T12:00:10+00:00` **Kumiho (bot)**: ▶️ Örnekle Dene: 💰 Ekonomi
- `2026-12-13T12:00:13+00:00` **p5**: f.daily
- `2026-12-13T12:00:14+00:00` **Kumiho (bot)**: daily
- `2026-12-13T12:00:17+00:00` **p5**: f.wallet
- `2026-12-13T12:00:18+00:00` **Kumiho (bot)**: wallet
- `2026-12-13T12:00:21+00:00` **p5**: f.help
- `2026-12-13T12:00:22+00:00` **Kumiho (bot)**: 💰 Gelişim ve Ekonomi 💰
- `2026-12-13T12:00:27+00:00` **p5**: f.pazar
- `2026-12-13T12:00:28+00:00` **Kumiho (bot)**: ℹ️ Ekonomi Paneli
- `2026-12-13T12:00:31+00:00` **Kumiho (bot)**: 🛒 Mağazadan bir eşya seçin:
- `2026-12-13T12:00:34+00:00` **Kumiho (bot)**: ℹ️ Satın Alma Onayı
- `2026-12-13T12:00:39+00:00` **p5**: f.inv
- `2026-12-13T12:00:40+00:00` **Kumiho (bot)**: • p5 Envanteri
- `2026-12-13T12:00:43+00:00` **p5**: f.help pay
- `2026-12-13T12:00:44+00:00` **Kumiho (bot)**: 💰 pay 💰
- `2026-12-13T12:00:47+00:00` **p5**: f.pay
- `2026-12-13T12:00:48+00:00` **Kumiho (bot)**: ❌ Eksik Parametre
- `2026-12-13T12:00:51+00:00` **p5**: f.pay @uye -5
- `2026-12-13T12:00:52+00:00` **Kumiho (bot)**: ❌ Eksik Parametre
- `2026-12-13T12:00:55+00:00` **p5**: f.pay uye 10
- `2026-12-13T12:00:56+00:00` **Kumiho (bot)**: pay
- `2026-12-13T12:00:59+00:00` **p5**: f.pay uye abc
- `2026-12-13T12:01:00+00:00` **Kumiho (bot)**: ❌ Eksik Parametre
- `2026-12-13T12:01:03+00:00` **p5**: f.help
- `2026-12-13T12:01:04+00:00` **Kumiho (bot)**: ⚙️ Yönetim ve Ayarlar ⚙️
- `2026-12-13T12:01:13+00:00` **p5**: f.help ses
- `2026-12-13T12:01:14+00:00` **Kumiho (bot)**: 🔨 SES 🔨
- `2026-12-13T12:01:17+00:00` **p5**: f.help oda
- `2026-12-13T12:01:18+00:00` **Kumiho (bot)**: 🎙️ room-setup 🎙️
- `2026-12-13T12:01:21+00:00` **p5**: f.oda
- `2026-12-13T12:01:22+00:00` **Kumiho (bot)**: 🎙️ Özel Ses Odası Kurulumu
- `2026-12-13T12:01:25+00:00` **Kumiho (bot)**: Bu paneli kullanma yetkiniz yok.
- `2026-12-13T12:01:28+00:00` **p5**: f.help cekilis
- `2026-12-13T12:01:29+00:00` **Kumiho (bot)**: 🎉 GIVEAWAY 🎉
- `2026-12-13T12:01:32+00:00` **p5**: f.help giveaway
- `2026-12-13T12:01:33+00:00` **Kumiho (bot)**: 🎉 GIVEAWAY 🎉
- `2026-12-13T12:01:36+00:00` **p5**: f.giveaway list
- `2026-12-13T12:01:37+00:00` **Kumiho (bot)**: 🎉 Çekiliş Sistemi Kurulumu
- `2026-12-13T12:01:40+00:00` **p5**: f.cekilis
- `2026-12-13T12:01:41+00:00` **Kumiho (bot)**: 🎉 Çekiliş Sistemi Kurulumu
- `2026-12-13T12:01:44+00:00` **Kumiho (bot)**: ❌ Yetkisiz
- `2026-12-13T12:01:47+00:00` **p5**: f.giveaway start sure:10m odul:Nitro
- `2026-12-13T12:01:48+00:00` **Kumiho (bot)**: 🎉 Çekiliş Sistemi Kurulumu
- `2026-12-13T12:01:51+00:00` **p5**: f.help ticket
- `2026-12-13T12:01:52+00:00` **Kumiho (bot)**: 🎫 TICKET 🎫
- `2026-12-13T12:01:55+00:00` **p5**: f.ticket
- `2026-12-13T12:01:56+00:00` **Kumiho (bot)**: 🎫 Ticket Sistemi Kurulumu
- `2026-12-13T12:01:59+00:00` **Kumiho (bot)**: Bu paneli kullanma yetkiniz yok.
- `2026-12-13T12:02:02+00:00` **Kumiho (bot)**: Bu paneli kullanma yetkiniz yok.
- `2026-12-13T12:02:05+00:00` **p5**: f.modpanel
- `2026-12-13T12:02:06+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:02:09+00:00` **p5**: f.help form
- `2026-12-13T12:02:10+00:00` **Kumiho (bot)**: 📝 FORM 📝
- `2026-12-13T12:02:13+00:00` **p5**: f.form
- `2026-12-13T12:02:14+00:00` **Kumiho (bot)**: 📝 Özel Form Sistemi
- `2026-12-13T12:02:17+00:00` **Kumiho (bot)**: Bu paneli kullanma yetkiniz yok.
- `2026-12-13T12:02:20+00:00` **p5**: f.oneri Hafta sonu etkinlikleri artsin
- `2026-12-13T12:02:21+00:00` **Kumiho (bot)**: ℹ️ Kullanım
- `2026-12-13T12:02:24+00:00` **p5**: f.suggest
- `2026-12-13T12:02:25+00:00` **Kumiho (bot)**: ℹ️ Kullanım
- `2026-12-13T12:02:28+00:00` **p5**: f.suggest Hafta sonu etkinlikleri artsin
- `2026-12-13T12:02:29+00:00` **Kumiho (bot)**: ℹ️ Kullanım
- `2026-12-13T12:02:32+00:00` **p5**: f.help rank
- `2026-12-13T12:02:33+00:00` **Kumiho (bot)**: ⭐ rank ⭐
- `2026-12-13T12:02:36+00:00` **p5**: f.rank
- `2026-12-13T12:02:37+00:00` **Kumiho (bot)**: rank
- `2026-12-13T12:02:40+00:00` **p5**: f.help seviye
- `2026-12-13T12:02:41+00:00` **Kumiho (bot)**: No command called "seviye" found.
- `2026-12-13T12:02:44+00:00` **p5**: f.help setup
- `2026-12-13T12:02:45+00:00` **Kumiho (bot)**: ⚙️ SETUP ⚙️
- `2026-12-13T12:02:48+00:00` **p5**: f.setup
- `2026-12-13T12:02:49+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi


```
