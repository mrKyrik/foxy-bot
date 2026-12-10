---
version: alpha
name: Kumiho
description: Hermes dili uyarlaması — keskin köşeler, electric lime, yumuşak kâğıt/navy zeminler, editoryal tipografi.
colors:
  primary: "#edff45"
  on-primary: "#0b0b24"
  lime-ink: "#556200"
  paper: "#f2f2f2"
  paper-soft: "#fdfdfd"
  navy: "#07071a"
  navy-panel: "#0d0d1e"
  navy-raised: "#141428"
  ink: "#0b0b24"
typography:
  display:
    fontFamily: Oswald
    fontSize: 3.4rem
    fontWeight: 400
    lineHeight: 1.05
    letterSpacing: "-0.01em"
  serif-accent:
    fontFamily: EB Garamond
    fontSize: 3.4rem
    fontStyle: italic
    fontWeight: 500
  body:
    fontFamily: Mona Sans
    fontSize: 1rem
    fontWeight: 400
    lineHeight: 1.6
  signal:
    fontFamily: JetBrains Mono
    fontSize: 0.72rem
    fontWeight: 700
    letterSpacing: "0.14em"
rounded:
  chip: 2px
  control: 3px
  card: 4px
  tile: 6px
  panel: 0px
spacing:
  tight: 8px
  base: 16px
  section: 112px
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.control}"
    padding: 11px 22px
  button-primary-hover:
    backgroundColor: "#d9ec2e"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.control}"
  button-on-lime:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.paper}"
    rounded: "{rounded.control}"
    padding: 16px 29px
---

## Overview

Kumiho, gravür defteri gibi durur, SaaS şablonu gibi değil: yumuşak kâğıt
(`#f2f2f2` / `#fdfdfd`) ve derin navy (`#07071a`) paneller 1px hairline'larla
bölünür; panellerin köşesi yoktur ve üst üste bindirilmez. Tek aksan electric
lime, yalnızca birincil eylemde ve aktif durumda konuşur. Kuzey yıldızı:
"Her bölüm tek fikir söyler; sayı, ikon ve kutu süs değildir."

Bu dil Hermes Agent'tan türetildi (kaynaklar aşağıda), birebir kopyalanmadı:
Hermes'in mavi markası yerine Kumiho'nun lime'ı geçti, gravür güneş/hands
motifi yerine botun kendi kare logo çerçevesi ve hairline hücre ızgarası kondu.

## Kaynaklar (analiz edilen Hermes kodları)

- Pazarlama sitesi `hermesagent.com` — kaynak kod kapalı repoda yok; canlı
  sayfa ölçüldü: marka mavisi `#0000f2`, kâğıt `#f2f2f2`, koyu `#19192f`,
  fontlar Oswald + Mona Sans (canlı CSS chunk'larında `hermes-portal-v2`
  alanları, 3px kontrol radius'u). Kompozisyon: numaralı özellikler
  (`#1 Connect`, `#2 Remember`…), ortalanmış editoryal hero yerine
  Kumiho'da sola yaslı başlık kullanılır.
- Açık kaynak `NousResearch/hermes-agent`:
  - `apps/desktop/src/app/redesign/tokens/shape.css` — radius sözlüğü
    (chip 2, control 3, card 4, surface 6, tile 12; "radius ne olduğunu söyler").
    Kumiho marketing sayfası bilerek daha keskin: 6px üstüne çıkmaz, panel 0px.
  - `apps/desktop/src/app/redesign/tokens/type.css` — Oswald display,
    Mona Sans gövde, JetBrains Mono yalnız raw data/signal için; display
    tracking `-1px` sınıfı, caption'lar açık tracking'li.
  - `apps/desktop/src/app/redesign/tokens/color.css` — ink merdiveni
    (metin asla %60 ink'in altına inmez), hairline'lar hep 1px.
  - `apps/desktop/src/app/redesign/tokens/motion.css` — 120/180/240ms,
    tek easing `cubic-bezier(0.2, 0.8, 0.2, 1)`, hover anında girer.
  - `apps/docs/src/styles/global.css` — doküman sitesi koyu navy
    (`#07070d`) + gold primary; Kumiho tanıtımı koyu hero/navy panelleri
    buradan, lime kimliği pazarlama sitesinden aldı.
- Pazarlama sayfasının kompozisyonu: numaralı özellikler (`#1 Connect`,
  `#2 Remember`…), ortalanmış editoryal hero yerine Kumiho'da sola yaslı
  başlık + kare çerçeveli logo; bölümler hairline ile ayrılır.

## Colors

- **Primary / electric lime (`#edff45`):** Tek imza rengi. Üzerindeki yazı
  navy (`#0b0b24`). Yalnız birincil buton, aktif nav çizgisi, mono etiket
  karesi, terminal prefix'i ve CTA bloğunda.
- **Lime ink (`#556200`):** Lime'ın açık zeminde AA veren koyulaştırılmış
  hâli (Hermes'in `accent-ink-light` mantığı). Lime'ın kendisi açık zeminde
  metin olarak kullanılmaz.
- **Paper / soft (`#f2f2f2`, `#fdfdfd`):** Açık panellerin yumuşak zemini.
- **Navy (`#07071a`) + panel (`#0d0d1e`):** Koyu paneller ve üst bar.
- **Ink merdiveni:** Ana metin tam ink, ikincil `%72`, en sessiz `%60`.
  %60'ın altına inilmez (Hermes'in LB-08 kuralı).

## Typography

- **Oswald 400:** Başlıklar, `clamp(2.2rem, 4.5vw, 3.4rem)`, uppercase,
  sıkı tracking. Display hep Oswald'dır; gövde asla display olmaz.
- **EB Garamond italic 500:** Başlık içi tek vurgu kelime (`büyürken`).
  Sayfada toplam en fazla birkaç kez.
- **Mona Sans 400/500:** Gövde metni.
- **JetBrains Mono 700:** Yalnız sinyal — eyebrow etiketleri, butonlar,
  nav, bölüm numaraları (`#1`), terminal. Mono her yerde kullanılmaz.

## Layout

- Tek sütun, 1180px içerik eni, 24px yan boşluk.
- Paneller tam genişlik, köşesiz, aralarında 1px hairline. Scroll-snap yok.
- Özellikler yüzen kart değil; 1px gap'li, hairline çerçeveli hücre ızgarası.
- Hero: solda yazı, sağda kare logo (içte 10px paspartu, dışta lime offset
  çizgi). Mobilde alt alta.

## Elevation & Depth

Gölge yok. Derinlik yalnız zemin basamağı (paper → navy-panel → navy-raised)
ve 1px hairline ile kurulur. Cam/blur (glassmorphism) kullanılmaz.

## Shapes

Radius, şeyin ne olduğunu söyler: chip 2px, buton/input 3px, kart/terminal
4px, en fazla surface 6px. Panel ve bölüm köşeleri 0px (Hermes desktop'ta
panel 9px'tir; marketing sayfası keskinliği için bilinçli sapma). Hap buton yok.

## Components

- `button-primary`: lime zemin, navy mono uppercase yazı, 3px köşe,
  hover'da `#d9ec2e`, active'de `scale(0.98)`.
- Terminal: navy gövde, üstte mono "Discord / Bağlı" şeridi, lime `f.`
  prefix'i. Trafik ışıkları kare ve tek renkli (süs değil, durum işareti).
- Nav: düz navy bar; aktif linkte 2px lime alt çizgi; logo Oswald,
  altında mono "DISCORD BOT".

## Do's and Don'ts

- Lime'ı arkaplan rengi olarak yayma; tek blok CTA dışında zemin lime olmaz.
- Açık zeminde lime metin kullanma; `lime-ink` kullan.
- Köşeleri büyütme: 6px üstü radius bu dilde yoktur.
- Gradyan, blur, gölge ekleme; derinlik zemin basamağıyladır.
- Mono'yu gövde metninde kullanma; yalnız sinyal ve terminalde.
- Sayı/ikon süsü ekleme: her hücrede numara + ikon + başlık birlikte anlamlıysa durur.

## Hareket

120ms hızlı durum geçişleri, tek easing. Bölüm girişleri framer-motion ile
hafif (opacity + 24-30px). `prefers-reduced-motion` altında her şey kapanır.

### Keşif hook'ları (Watermelon + Anime.js referanslı)

- **Scroll progress:** fixed 2px lime çizgi (`useScroll` + spring), nav'ın altında.
- **Komut şeridi (ticker):** navy zemin, mono komutlar, lime kare ayraçlar;
  30s doğrusal kaydırma, hover'da durur. Sonsuz döngü yasağının tek istisnası
  budur ve caret ile birlikte reduced-motion'da kapanır.
- **Hero:** başlık satırları maskeden kayarak girer; logo/metin scroll'a bağlı
  hafif parallaks (logo +48px, metin −24px); altta "Keşfetmek için kaydır"
  çizgisi.
- **Terminal daktilosu:** komut görünüme girince yazılır (55ms/harf), kare
  caret yanıp söner, yanıt sonra opacity ile gelir.
- **Sayaçlar:** 100+ komut / 18 panel sayfası / 6 öne çıkan sistem; görünüme
  girince 0'dan sayar, tek easing, 1s.

Anime.js (v5) `onScroll` + timeline deseni referans alındı ama ikinci bir
animasyon motoru eklenmedi: framer-motion aynı işi (scroll-linked, stagger,
inView) zaten yapıyor.
