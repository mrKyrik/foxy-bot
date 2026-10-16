# 🌸 Kumiho Bot - Tanıtım Sayfası (Landing Page)

Kumiho Bot'un genel özelliklerini, istatistiklerini ve yeteneklerini topluluklara tanıtan yüksek performanslı, modern ve reaktif açılış sayfası (landing page).

---

## 🏛️ Mimari ve Özellikler

- **Çekirdek:** React 19 + Vite 8
- **Kod Denetimi:** Oxlint (`oxlint`) ile ultra hızlı statik analiz
- **Etkileşim ve Animasyon:** Framer Motion (`framer-motion`) ile kaydırma (scroll) ve giriş efektleri
- **İkon Seti:** Lucide React (`lucide-react`)
- **Tasarım Dili:** Neon & mor tonlarıyla zenginleştirilmiş modern karanlık tema, cam morfizim (glassmorphism) kart tasarımları, duyarlı (responsive) mobil uyumlu ızgara mimarisi

---

## 📂 Bileşen Yapısı

```
web/landing/src/
├── components/
│   ├── Hero.jsx            # Bot avatarı, slogan, "Sunucuna Ekle" ve "Dokümantasyon" CTA butonları
│   ├── Features.jsx        # Moderasyon, ekonomi, seviye, özel ses ve Oracle DB kartları
│   ├── Stats.jsx           # Sunucu sayısı, toplam kullanıcı ve ping sayaçları
│   ├── Preview.jsx         # Discord arayüzü ve bot komut embed canlandırmaları
│   └── Footer.jsx          # GitHub linki, lisans, bot davet bağlantısı ve yasal bildirimler
├── App.jsx                 # Ana düzenleyici bileşen
└── index.css               # Evrensel tasarım değişkenleri ve renk paleti
```

---

## 🚀 Yerel Geliştirme Ortamı Kurulumu

### 1. Gereksinimler
- Node.js 20.x veya üstü
- npm / pnpm / yarn

### 2. Bağımlılıkları Yükleme
```bash
cd web/landing
npm install
```

### 3. Geliştirme Sunucusunu Başlatma
```bash
npm run dev
```
Sayfa varsayılan olarak `http://localhost:5173` (veya bir sonraki boş portta) açılacaktır.

### 4. Kod Denetimi (Lint)
```bash
npm run lint
```

### 5. Üretim Derlemesi (Build)
```bash
npm run build
```
Statik varlıklar `dist/` dizinine çıkarılır.
*(Not: Uzak sunucuda doğrudan build çalıştırmayınız; derlemeyi yerel ortamda veya CI/CD boru hattında gerçekleştiriniz.)*
