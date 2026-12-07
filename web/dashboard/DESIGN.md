# Kumiho Panel — Tasarım Sistemi ("Hermes Dili, Açık Tema")

> Discord sunucu yönetim paneli için tek tasarım dili.
> Kuzey yıldızı: **Kâğıt üzerinde mürekkep; tek baskın renk electric lime; dokuz kuyruk, tek defter.**
>
> Bu dosya `src/index.css` değişkenlerinin karşılığıdır. Renk/tipografi değiştirirken
> önce burayı, sonra CSS'i güncelle.

Model: Hermes Agent web sitesi — keskin çerçeveler, tek flat baskın renk,
condensed büyük harfler, monospace veriler ve dithered (noktalı) gravürler.

## Tipografi

| Rol | Aile | Kullanım |
| --- | --- | --- |
| Gösteri | **Barlow Condensed** (500–700, büyük harf) | Başlıklar, marka adı, büyük sayılar |
| Gövde | **Manrope** (400–800) | Arayüz metni, butonlar, formlar |
| Veri | **JetBrains Mono** | Kullanıcı/sunucu ID'leri, log saatleri, boş durum metni |

- Başlıklar `h1/h2/h3` üzerinden otomatik condensed + büyük harf gelir; sayfa başlığı `.page-title`.
- Sayılar `font-variant-numeric: tabular-nums` ile hizasız titremesin.
- Küçük etiketler (`.kicker`, `.ledger-label`): 0.68–0.7rem, kalın, harf aralıklı, büyük harf.

## Renk

| Token | Değer | Anlam |
| --- | --- | --- |
| `--bg-color` | `#f5f7f0` | Açık kâğıt zemin |
| `--bg-deep` | `#ffffff` | Kenar çubuğu |
| `--panel-bg` | `#ffffff` | Panel yüzeyi |
| `--panel-border` | `rgba(17,21,8,.12)` | Mürekkep kenar çizgisi |
| `--text-primary` | `#111508` | Mürekkep |
| `--text-secondary` | `#47503a` | İkincil metin |
| `--text-muted` | `#7d8a68` | Soluk metin, etiket |
| `--accent` | `#4D7C0F` | Koyu lime — metin/ikon vurgusu (açık zeminde okunabilir) |
| `--accent-fill` | `#C8FF2E` | Electric lime — yalnızca blok dolgular (aktif menü, birincil buton), metin mürekkep |
| `--accent-red` | `#DC2626` | Tehlike — yalnızca uyarı/admin anlamında |

Uyumluluk: `--color-cyan` eski değişken adıdır; değeri `--accent` ile aynıdır.
Yeni kodda `--accent` / `--accent-fill` kullan.

Zemin dokusu: gövdede çok soluk mürekkep halftone noktaları (gravür hissi).
Bunun dışında gradyan yok.

## Yüzeyler ve bileşenler

- **Köşeler keskin:** `--radius-panel` ve `--radius-chip` **2px**. Cam/glow/blur yok.
- **Kartlar kesikli çerçeveli:** `.glass-panel` ve `.ledger` 1px dashed mürekkep kenarlı;
  satır ayraçları noktalı. Kenar çubuğu gövdesi düz çizgilidir.
- **Defter istatistiği** (`.ledger`): üç hücreli tek panel; uyarılar ilk sırada ve kil kırmızısı
  değerle görünür. Devasa monument sayılar yok.
- **Aktivite satırları**: olay ikonu rozeti + göreli zaman (tam tarih tooltip'te) +
  mono ID; satır tıklanınca ilgili log sayfasına gider.
- **Navigasyon**: aktif öğe düz electric-lime blok, mürekkep yazı; sıra numarası sağda.
- **Butonlar**: köşesiz; birincil buton lime dolgu + mürekkep yazı.

## Dithered Kumiho sanatı

`src/components/DitherFox.jsx`: tek kökten açılan **dokuz nokta-dizili kuyruk yayı**
(yüz yok — kuyruklarla üst üste bindiği için kaldırıldı). Kullanım yerleri:
giriş ekranı köşesi, log boş durumları (`LogPageLayout`), panel boş/yükleniyor durumları.
Kenar çubuğu markası daha küçük `TailMark` bileşenidir (aynı kuyruk dili).

## Hareket

- Sayfa geçişi: fade + hafif rise. Döngüsel animasyon yalnızca yükleme göstergesi ve
  timeline portalında. `prefers-reduced-motion` altında hepsi kapanır.

## Yapılmayacaklar (AI-slop listesi)

- Yuvarlak köşe, glassmorphism, glow, mavi/mor teknoloji gradyanı.
- Her başlığın üstünde renkli ikon kutusu; sol kenar vurgu şeridi; ortalanmış her şey.
- Uydurma KPI/metrics — yalnızca API'den gelen gerçek sayılar.

## Durumlar

Her veri ekranı üç durumu göstermeli: yükleniyor (tilki kuyrukları + "Defter açılıyor…"),
boş (kuyruklar + ne olacağını söyleyen tek cümle), dolu.
