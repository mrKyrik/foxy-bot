# UX-SIM2 — Puanlama Rubrigi

PERSONAS.md'deki görevler bu rubrigle puanlanır. Puanlayıcı, persona kaydındaki
**adım dökümü + alıntılar** üzerinden konuşur; kendi başına "olmuştur" demez.
Kod incelenmez, snapshot metni esastır.

## Puanlar (görev başına)

| Puan | Adı | Tanım |
|---|---|---|
| 2 | **Tamamlandı** | Kriterde tanımlı ölçülebilir çıktı gerçekleşti: doğru komuta/Panele ulaşıldı, istenen seçim yapıldı, onay/sonuç mesajı görüldü. Persona bunu alıntıyla doğruladı. |
| 1 | **Kısmi** | Kriterin çekirdek çıktısı gerçekleşti **ama** bunlardan en az biri var: (a) ≥1 yanlış yola girildi ve ancak geri dönüp toparlandı, (b) en az bir takılma noktası yaşandı (metni yanlış okuma, alanı bulamama, tereddüt edip geri adım atma), (c) kriterin ikincil parçası eksik (örn. sonucuna ulaşıldı ama onay geri bildirimi görülmedi/doğrulanamadı). |
| 0 | **Başarısız** | Kriter karşılanmadı: hedef yüzeye ulaşılamadı, görev yarım bırakıldı, yanlış nesne üzerinde başarıldı (örn. başkasının bakiyesini kendi bakiyesi sanmak), veya persona doğru sonuca ulaşsa bile bunu snapshot metninden doğrulayamadı. |

**Sınır kuralları**

- Ölçülebilir çıktı = kriter satırındaki en az bir somut olay (komut/pane/butona
  ulaşma, seçim yapma, ekranda görünen onay metni). "Anladım/galiba oldu" puan değildir.
- Persona doğru yere, yanlış gerekçeyle vardıysa ve bunu alıntıyla savunamıyorsa
  en fazla **Kısmi** alır.
- Bir görevde kriter **parçalı** yazılmışsa (iki koşul), çekirdek koşul + bir
  ikincil koşul = Tamamlandı; yalnız çekirdek = Kısmi.
- P4 görevlerinde dil koşulu kriterin parçasıdır: akış İngilizce metinlerle
  bitmediyse sonuç alınmış görünse bile en fazla **Kısmi**; Türkçe bir adım
  görevin kendisini bozuyorsa (P4-2) **Başarısız** olabilir.

## Metrikler (her görev için doldurulur)

### 1. Adım sayısı
- Tanım: Personanın kayda geçen her eylemi bir adımdır — komut yazma, buton/seçim
  yapma, menü açma. Salt okuma adımı sayılmaz; seçim yapmadan aynı ekranda
  durmak adım değildir.
- Kayıt örneği: `Adım: 5 (optimal yol: 3)`.
- Optimal yol: değerlendiricinin görev metnini okuyarak snapshot'lar üzerinden
  tahmin ettiği en kısa yol. Sapma = adım − optimal.

### 2. Takılma noktası (alıntıyla)
- Tanım: Personanın ilerleyemediği, yanlış seçim yaptığı veya tereddüt ettiği an.
- Zorunlu kayıt: (a) personanın o anki cümlesi, (b) ekrandaki metinden **birebir
  alıntı**, (c) neden takıldığı (metin belirsiz / etiket bulunamadı / iki seçenek
  ayırt edilemedi vb.).
- Alıntısız takılma kaydı geçersizdir; "zorlandı" demek puanlamada kullanılmaz.

### 3. Yanlış yol sayısı
- Tanım: Personanın seçtiği ama işe yaramayan seçenek sayısı. Her yanlış seçim
  (geri dönülen menü, yanlış panele giriş, boşa gönderilen komut) bir yanlış
  yoldur; aynı yanlışa tekrar düşmek ayrıca sayılır.
- Beklentiden dönüş otomatik sayılmaz: persona yanlış yere gittiğini fark edip
  kendisi döndüyse bu, yanlış yol + toparlanma olarak yazılır (Kısmi'ye etki eder).
- Kayıt örneği: `Yanlış yol: 2 (P3-2 adım 3: geçmişi DM'de aradı; adım 6: yanlış sekme)`.

### 4. "0 bilgiyle" testi
Soru: **Bu görev, yalnız o an sunulan snapshot metinleri + görünür etiketlerle
çözülebiliyor mu?** Persona snapshot'ta geçmeyen bir komut adı/terim/jargon
bilerek başarılı olabildiyse cevap hayırdır.

| Sonuç | Anlamı |
|---|---|
| **Evet** | Görev, snapshot'taki metin/etiketler üzerinden, dış bilgi olmadan yapılabiliyor. |
| **Kısmen** | Görev yapılabiliyor ama kritik bir bilgi snapshot'ta dolaylı/belirsiz geçiyor (örn. komut adı var, neyi açacağı belirsiz). Eksik bilginin ne olduğu alıntıyla yazılır. |
| **Hayır** | Başarı, snapshot'ta görünmeyen bir bilgiyi gerektiriyor (görünmez komut adı, snapshot'ta karşılığı geçmeyen terim, yardım dışı kısayol vb.). Bu, görev tanımının değil **yüzeyin** bulgusudur; görev kayda "Hayır — yüzey eksikliği" diye işlenir. |

Değerlendirici bu testi her görev için ayrıca işaretler; persona başarısız olsa
bile 0-bilgi testi "Evet" ise sorun yüzeyde değil persona kaydındadır — tersi de geçerlidir.

## Görev kayıt formu (her görev için bir kopya)

```
Görev:      P3-1
Puan:       2 / 1 / 0 — Tamamlandı / Kısmi / Başarısız
Adımlar:    N (optimal: M) — sapma: N-M
Yanlış yol: K — [kısa liste]
Takılma:    yok / <adım no>: "<personanın cümlesi>" | ekran alıntısı: "<...>"
0 bilgiyle: Evet / Kısmen / Hayır — <eksik bilgi, varsa>
Kanıt:      <kriteri karşılayan onay/sonuç metninden alıntı>
```

## Persona toplamı ve yorum eşikleri

Persona puanı = görev puanları toplamı / (görev sayısı × 2). Bu bir **bulgu
özeti**dir, hüküm değildir; eşikler yalnız hangi yüzeyin önce inceleneceğini
gösterir:

| Oran | Yorum |
|---|---|
| ≥ 0,85 | Yüzey bu persona için akıcı; kalan takılmalar tekil sürtünme olarak listelenir. |
| 0,60–0,84 | Belirli adımlar (genelde ilk giriş / panel konumu) sistematik sürtünme üretiyor; takılma alıntıları adim adim incelenir. |
| < 0,60 | Persona yüzeyi "0 bilgiyle" kullanamıyor; önce giriş noktası (tur/kurulum/yardım) ve hata dili gözden geçirilir. |

## Tutarlılık kuralları

1. Aynı takılma **iki farklı personada** da yaşandıysa bu bir yüzey bulgusudur;
   tek personada yaşanırsa kayıt yalnız o personaya ait deneyim olarak geçer.
2. Takılma alıntısı iki kayıtta aynı metne işaret ediyorsa ikisi de aynı bulgu
   başlığı altında toplanır (metin tek, alıntı çift).
3. "Hayır" 0-bilgi testi, puan ne olursa olsun ayrıca raporlanır: yüzeyin
   snapshot'ında eksik olan bilgi açıkça yazılır.
4. Puan, kayıt formundaki alıntılara dayanmak zorundadır; alıntısı olmayan
   Tamamlandı kaydı Kısmi'ye, alıntısı olmayan Kısmi kaydı kayda puansız
   ("kanıt yok") olarak düşürülür.
