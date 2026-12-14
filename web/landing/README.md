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
│   ├── Hero.jsx            # Bot avatar, slogan, "Add to your server" and "Explore features" CTA buttons
│   ├── Features.jsx        # Moderation, economy, leveling, private voice, and Oracle DB cards
│   ├── Stats.jsx           # Server count, total users, and ping counters
│   ├── Preview.jsx         # Discord interface and bot command embed simulations
│   └── Footer.jsx          # GitHub link, license, bot invite link, and legal notices
├── App.jsx                 # Main root component
└── index.css               # Universal design variables and color palette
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
