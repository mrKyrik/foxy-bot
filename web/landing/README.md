# 🌸 Kumiho Bot - Landing Page

A high-performance, modern, and reactive landing page that introduces Kumiho Bot's general features, statistics, and capabilities to communities.

---

## 🏛️ Architecture and Features

- **Core:** React 19 + Vite 8
- **Code Audit:** Ultra-fast static analysis with Oxlint (`oxlint`)
- **Interaction and Animation:** Scroll and entrance effects with Framer Motion (`framer-motion`)
- **Icon Set:** Lucide React (`lucide-react`)
- **Design Language:** Modern dark theme enriched with neon & purple tones, glassmorphism card designs, responsive mobile-friendly grid architecture

---

## 📂 Component Structure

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

## 🚀 Local Development Environment Setup

### 1. Requirements
- Node.js 20.x or higher
- npm / pnpm / yarn

### 2. Installing Dependencies
```bash
cd web/landing
npm install
```

### 3. Starting the Development Server
```bash
npm run dev
```
The page opens by default at `http://localhost:5173` (or at the next free port).

### 4. Code Audit (Lint)
```bash
npm run lint
```

### 5. Production Build
```bash
npm run build
```
Static assets are output to the `dist/` directory.
*(Note: Do not run a build directly on the remote server; perform the build in the local environment or the CI/CD pipeline.)*
