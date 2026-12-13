# EMU-R7-P5 Raporu — Giveaway + Öneri Zinciri Doğrulama (N16+N18+DEC-D2/D3)

- Persona: **p5 "etkinlik"** (Etkinlik rolü; grant'li oturum varsayımı görevde), locale `tr`, oturum `emu-9`
- Sunucu: `127.0.0.1:8799` (canlı), önce `git merge main` (fast-forward → 18bcdb2, FIX-R6+DEC entegreli main)
- Yöntem: sıfır bilgi (yalnız `f.help`/`f.tur` biliniyor), kaynak kod okunmadı; emu README + `client.py` kullanıldı.
  `client.py`'de reaction yardımcısı yok; tepki adımları aynı istemcinin taşımasıyla ham `{"type":"reaction",...}` payload'ı gönderildi.
- Toplam eylem: **39 adım** (≥12 şartı karşılandı). Ham kayıt: `persona-p5-transcript-r7.md`
  (ana oturum + ekte **admin vekili p2 "mayasem"** oturumu `emu-13`, açıkça etiketli).

## Özet hüküm (R7 doğrulama, üç uç nokta kanıtıyla)

| Bacak | p5'in kendi oturumu | Admin vekili (p2) oturumu |
|---|---|---|
| `giveaway list` | ✅ çalıştı (prefix + DM) | ✅ çalıştı |
| `giveaway start` (DEC-D3 grant) | ❌ **hâlâ tıkalı**: prefix / slash / panel üçünde de "Yetki reddedildi" | ✅ başladı (ama bu admin görünürlüğü; grant kanıtı değil) |
| Katılım tepkisi 🎉 | — (başlatılamadığı için yok) | ✅ tepki kaydedildi |
| `giveaway end` | — | ⚠️ onay mesajı geldi ama kazanan duyurusu STATE'te görünmüyor |
| `giveaway reroll` | — | ❌ prefix + slash: "Mesaj Bulunamadı" |
| `giveaway edit` (DEC-D2) | ❌ (p5 yardımı yalnız `list` gösteriyor) | ❌ prefix + slash: "Mesaj Bulunamadı"; kayıt atomik korundu |
| Öneri sunma (N18) | ❌ kanal seed'lenmemiş: prefix + slash "Kanal Ayarlanmamış" | ✅ kanal ayarlandı, öneri #1 yayınlandı |
| Oy verme | — | ✅ 👍 tepki kaydedildi (tally güncellenmiyor) |
| Durum değiştirme | — | ❌ approve/deny: "Öneri Mesajına Ulaşılamadı" (iki uç) |
| Yazar DM'i | — | ❌ gözlemlenemedi: durum hiç değişmediği için DM gelmedi (yalnız hoş geldin DM'i) |

**Sonuç:** R6'da tıkanan bacakların çoğu R7'de de emu içinde tıkalı; ancak tıkanma noktaları netleşti:
(1) p5'in grant'i canlı sunucuda hiçbir uçta açılmıyor, (2) edit/reroll/öneri-durum yolları aynı
"orijinal mesajı bulamama" duvarına çarpıyor (fake kanal mesaj-fetch'i), (3) öneri kanalı seed'i eksik.
Bunlar emu yüzey/seed kusurları olabilir; gerçek Discord'da çalışıp çalışmadıkları bu koşudan çıkarılamaz —
kanıt, üç uç nokta transcript'iyle aşağıda.

---

## Keşif adımları (1-4) — neden bu adımlar?

| # | Komut | Neden | Sonuç |
|---|---|---|---|
| 1 | `f.help` | Sıfır bilgi keşfi: hangi kategoriler/kontroler var? | Yardım merkezi açıldı (kategori select'i) |
| 2 | `f.help giveaway` | Giveaway alt komutları bu persone görünüyor mu? | Yalnız **`list`** listelendi; start/edit/end/reroll görünmüyor |
| 3 | `f.tur` | Turda giveaway nasıl anlatılıyor, üyeye mi yöneticiye mi? | Tur paneli açıldı |
| 4 | Tur → Eğlence butonu (`tur:category:eglence`) | `/giveaway` turda ne deniyor? | "`/giveaway` = Yöneticiler başlatır; herkes 🎉 tepkisiyle katılır (yetki gerekir)" |

## Senaryo N16/DEC-D3 — `giveaway list/start`, katılım, reroll

**NE OLMASINI BEKLERDIM:** p5 Etkinlik yöneticisi (grant'li) olarak `f.giveaway start <süre> <ödül> [kazanan]`
ile çekiliş başlatabilmeli; duyuru embed'inde 🎉 ile katılımın sayıldığını görmeli; bitirince kazanan
duyurulmalı; `reroll` ile yeni kazanan açıklanabilmeli.

| # | Adım | Neden | Sonuç |
|---|---|---|---|
| 5 | `f.giveaway list` | Baz çizgi: mevcut çekiliş var mı, liste herkese açık mı? | ✅ "🎊 Aktif Çekiliş Yok" + "Yeni Çekiliş = `/giveaway start`" alanı |
| 6 | `f.giveaway start` (çıplak) | Grant açılıyor mu; açılmıyorsa kullanım gösteriliyor mu? | ❌ "❌ Yetki reddedildi" (kullanım değil, yetki duvarı) + yardım butonu |
| 7 | Yardım butonu (`helpbutton:_help_button`) | Reddeden mesaj, doğru sözdizimini öğretiyor mu? | ✅ "Örnek kullanım: `f.giveaway start [duration] [prize] [winners_count]`" |
| 8 | `f.help giveaway start` | Parametreler/bayi metni ne diyor? | Sözdizimi + "özel yetki verilmiş roller kullanabilir" metni |
| 9 | `f.giveaway start 1h Nitro 1` | Argümanlı deneme (çıplak deneme argüman eksikliğine de bağlanabilirdi) | ❌ yine "Yetki reddedildi" |
| 10 | `/giveaway start 1h Nitro 1` (slash) | DEC-D3 iddiası slash'te de açılmalı — ikinci uç | ❌ yine "Yetki reddedildi" |
| 11 | `f.giveawaypanel` | DEC-D3'ün asıl onardığı yüzey panel girişi — üçüncü uç | ❌ yine "Yetki reddedildi" |
| 12 | `f.giveaway` (çıplak grup) | Grup görünümü bari açılıyor mu? | ❌ o da red; `list` herkese açıkken grubun kendisi kapalı (sürtünme) |

**Proxy keşfi (ara adım):** p1/p3 oturumlarında da yardım yalnız `list` gösterdi; **p2 ve p4** tam küme
(edit/end/list/reroll/start) görüyor. Zinciri davranışsal doğrulamak için p2 ("mayasem") admin vekili
seçildi. Oturum izolasyonu (H6) gereği vekilin eylemleri p5'in DB'sini açamaz — bu bilinçli ve adım 38'de kanıtlı.

| # | Adım (p2 vekil) | Neden | Sonuç |
|---|---|---|---|
| 19 | `f.giveaway start 10m Film Gecesi Bileti 1` | Zincirin devamı (katılım/edit/end) için aktif çekiliş gerekli | ✅ Duyuru embed'i ("🎊 YENİ ÇEKİLİŞ!") + onay embed'i (Mesaj ID `99001`, kanal `<#2001>`, Kazanan 1) |
| 20 | Mesaj `m7`'ye 🎉 tepkisi | Katılım yolu: tepki = giriş | ✅ STATE `reactions`'da mayasem 🎉 kaydedildi; embed'de katılım sayacı yok/güncellenmiyor |
| 26-27 | `f.help giveaway end` → `f.giveaway end 99001` | Reroll öncesi bitirme; kazanan duyurusu görünüyor mu? | ⚠️ "✅ Çekiliş Bitirildi … kazanan açıklandı" onayı geldi ama STATE'te ne duyuru mesajı ne güncellenmiş embed var (m7 değişmedi) |
| 28 | `f.giveaway reroll 99001` | N16'nın reroll bacağı | ❌ "❌ Mesaj Bulunamadı" |
| 29 | `/giveaway reroll` (slash) | İkinci uç kanıtı | ❌ aynı duvar |

**NE OLDU / hüküm:** p5'in kendi grant'i üç uçta da açılmadı (adım 9 prefix, 10 slash, 11 panel) —
DEC-D3 sonrası R7'de bu bacak **hâlâ tıkalı** (en azından canlı emu sunucusunda). Proxy zincirde
start ✅ ve katılım ✅; end onayı var ama kazanan duyurusu emu STATE'inde yok; reroll mesaj-fetch duvarına çarpıyor.

## Senaryo DEC-D2 — Bitmeden `giveaway edit`

**NE OLMASINI BEKLERDIM:** Süre dolmadan ödül/süre/kazanan sayısı düzenlenebilmeli, duyuru embed'i yeni
değerlerle güncellenmeli; bitmiş çekiliş düzenlenememeli; geçersiz düzenleme hiçbir şeyi değiştirmemeli.

| # | Adım (p2 vekil) | Neden | Sonuç |
|---|---|---|---|
| 21 | `f.help giveaway edit` | Sözdizimi/semantik (toplam süre mi, ek süre mi?) | `f.giveaway edit <message_id> [duration] [winners_count] [prize]`; süre = yaratımdan itibaren yeni TOPLAM. **Kusur:** `tr` oturumda açıklama İngilizce + render edilmemiş `{prefix}` placeholder'ı |
| 22 | `f.giveaway edit 99001 20m 2 İki Kisilik Film Bileti` | Ödül+süre+kazanan birlikte düzenleme — ana uç | ❌ "❌ Mesaj Bulunamadı / Orijinal çekiliş mesajı bulunamadı" |
| 23 | Slash `/giveaway edit` | İkinci uç kanıtı | ❌ aynı duvar |
| 24 | `f.giveaway list` | Başarısız edit kayda zarar verdi mi? (atomiklik) | ✅ Kayıt sağlam: ödül/bitiş/kazanan ilk hâlinde (99001, Kazanan 1) |
| 25 | `f.giveaway edit m7 …` | STATE mesaj id'si mi bekleniyor? | ❌ Converter reddi "❌ Geçersiz bilgi" (yalnız tam sayı/snowflake formu geçiyor, fakefetch de bulamıyor) |

**NE OLDU / hüküm:** DEC-D2 edit emu içinde **ulaşılamaz**: kabul edilen tek id formu (sayısal) fake
kanalda bulunamıyor. İyi haber: red atomik — list kanıtıyla kayıt bozulmadı. Ürün tarafında gerçek
Discord'da çalışması muhtemel; emu'da kanıtlanamıyor. Ayrıca yardım metnindeki İngilizce + `{prefix}`
sızıntısı bağımsız küçük kusur (adım 2'deki grup yardımında da edit açıklaması İngilizce).

## Senaryo N18 — Öneri sun, oy ver, durumu değiştir, yazar DM'i

**NE OLMASINI BEKLERDIM:** Üye öneri sunabilmeli (kanal tanımlıysa), 👍/👎 ile oy verebilmeli;
yönetici durumu değiştirmeli (onay/red/değerlendirme); yazar yeni durumu DM ile öğrenmeli.

| # | Adım | Neden | Sonuç |
|---|---|---|---|
| 13 | `f.help oneri` | Öneri komutu keşfi (Türkçe sezgi) | ✅ `f.suggest\|oneri [text]`, `suggest send` bulundu |
| 14 | `f.help suggest send` | Sözdizimi | ✅ `f.suggest [send\|gonder] <metin>` |
| 15 | `f.oneri` (çıplak, p5) | Yardım metni üyeye "kullanım bilgisi" vaat ediyor; ne açılıyor? | ⚠️ Üyeye **admin kurulum paneli** açıldı (kanal select + pasif Kaydet). Vaatle çelişiyor; ama bkz. adım 18 — eylemler korunuyor |
| 16 | `f.oneri <metin>` (p5) | Ana akış: öneri gönderme | ❌ "❌ Öneri Kanalı Ayarlanmamış — yönetici `f.suggest channel #kanal` kullanmalı" |
| 17 | `/suggest send <metin>` (p5, slash) | İkinci uç | ❌ aynı duvar |
| 18 | Kurulum panelinde "Hızlı Kurulum" butonu (p5) | Üye paneli gerçekten çalıştırabiliyor mu? (yetki sınırı) | ✅ Koruma çalışıyor: "Bu paneli kullanma yetkiniz yok" (ephemeral red) |
| 30 | **[vekil p2]** `f.suggest channel genel` | Kanalı tanımlayıp zinciri açmak (admin proxy, etiketli) | ✅ "✅ Öneri Kanalı Ayarlandı" `<#2001>` |
| 31 | **[vekil p2]** `f.oneri <metin>` | Öneri kartı + durum alanı oluşuyor mu? | ✅ "💡 Öneri #1", Durum = 🕐 İnceleme Bekliyor, Oylama alanı; buton yok, oy = tepki (footer) |
| 32 | **[vekil p2]** Karta 👍 tepkisi | Oy verme yolu | ✅ Tepki kaydedildi; embed'deki Oylama alanı statik metin — **tally/sayaç güncellenmiyor** |
| 33-34 | `f.help suggest` / `f.help suggest approve` | Durum komutları keşfi | ✅ approve/channel/consider/deny/send listelendi; approve sözdizimi `[suggestion_id] [reason]` |
| 35 | **[vekil p2]** `f.suggest approve 1 <sebep>` | Durum değişimi ana uç | ❌ "❌ Öneri Mesajına Ulaşılamadı" |
| 36 | **[vekil p2]** Slash `/suggest approve` | İkinci uç | ❌ aynı duvar |
| 37 | **[vekil p2]** `f.suggest deny 1 …` | Üçüncü yol (red) de aynı duvarda mı? | ❌ aynı duvar; kart hâlâ "İnceleme Bekliyor" |
| — | DM kanalı kontrolü (p2 STATE) | Yazar DM'i geldi mi? | ❌ Gelmedi: DM'de yalnız hoş geldin mesajı. Durum hiç değişmediğinden DM bacağı emu'da **gözlemlenemez** (ürünün DM'i bozuk demek değil; zincir DM'den önce kırılıyor) |
| 38 | **p5** `f.oneri <metin>` tekrarı | Vekilin kanal ayarı p5 oturumuna sızıyor mu? (isolasyon) | ✅ Sızmıyor: p5 yine "Kanal Ayarlanmamış" — H6 izolasyonu davranışsal kanıtlı; vekil p5'i açamaz |
| 39 | **p5 DM** `f.giveaway list` (`channel_id="dm"`) | DM bağlamında liste davranışı | ✅ Çalıştı: "Aktif Çekiliş Yok" (guild_only duvarı yok) |

**NE OLDU / hüküm:** p5 kendi oturumunda öneri sunamıyor (kanal seed'i yok; kurulum panelini açması
da eylemde yetkisiz). Vekil zincirinde submit ✅ ve oy tepkisi ✅; fakat durum değişimi üç yolda da
mesaj-fetch duvarında duruyor ve yazar DM'i hiç tetiklenemiyor. Ek gözlemler: çıplak `f.oneri`'nin
üyeye admin paneli açması (yardım vaadiyle çelişki) ve oy sayacının embed'de görünmemesi.

## Bulgu/Friction listesi (öncelik sırasız)

1. **DEC-D3 grant bacağı p5 için kapalı (3 uçta red).** `f.help giveaway` p5'e yalnız `list` gösteriyor.
   Ya seed'deki grant satırı canlı sunucuda yok/uyuşmuyor, ya sunucu kodu eski; her iki durumda R7 kanıtı: kapalı.
2. **Mesaj-fetch duvarı:** `giveaway edit`, `giveaway reroll`, `suggest approve/deny` — hepsi
   "mesaj bulunamadı/ulaşılamadı" ile bitiyor (prefix+slash). DEC-D2 ve durum-DM bacakları emu'da kanıtlanamıyor.
3. **Kazanan duyurusu görünmez:** `giveaway end` onayı "açıklandı" diyor; STATE'te duyuru yok, embed değişmiyor.
4. **Öneri kanalı seed eksik:** taze oturumda kanal yok; üye kurulumu çalıştıramıyor → N18 başlangıç bacağı p5 için kapalı.
5. **Yardım i18n sızıntısı:** `giveaway edit` açıklaması `tr`'de İngilizce + `{prefix}` placeholder'ı render edilmemiş
   (adım 2 ve 21); grup yardımı edit satırı da İngilizce.
6. **Çıplak `f.oneri` üyeye admin paneli açıyor** (adım 15) — yardım metni "üyeye kullanım bilgisi" diyor;
   panel eylemleri adım 18'de doğru reddedildi ama panelin açılması başlı başına sürtünme.
7. **Katılım/oy sayaçları:** 🎉 katılımı ve 👍 oyu embed'e yansımıyor (kayıt STATE reactions'ta var, görünür sayaç yok).
8. **Çıplak `f.giveaway` grubu reddediliyor** (adım 12) — `list` herkese açıkken grubun red cevabı kafa karıştırıcı.

## Doğrulanan olumlu davranışlar

- `f.giveaway list` herkese açık ve doğru (boş liste + aktif liste, adım 5/24); DM'den de çalışıyor (39).
- Yetki redleri tek embed, yardım butonuyla doğru sözdizimini öğretiyor; panel koruma mesajları net (6, 18).
- Başarısız edit atomik: kayıt listede ilk hâliyle duruyor (24).
- Öneri kartı akışı: kanal ayarı → öneri #1 → "İnceleme Bekliyor" → tepkiyle oy (30-32, vekil).
- Oturum izolasyonu: vekilin ayarları p5 oturumuna sızmıyor (38).
