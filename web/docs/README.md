# 📚 Kumiho Bot - Documentation Portal

This portal is the official documentation center detailing all systems, commands, database schemas, and architecture of the **Kumiho Bot** ecosystem. It is built with [Docusaurus 3](https://docusaurus.io/) and contains guides for both server administrators and bot developers.

---

## 🏛️ Architecture and Components

- **Core Infrastructure:** Docusaurus 3.10.x & React 19
- **Style & Theme:** Prism React Renderer (GitHub Light & Dracula Dark syntax highlighting), modern Microsoft Fluent design language
- **Custom Components (`src/components/`):**
  - `<DiscordEmbed>`: A reactive component that simulates Discord rich embed boxes one-to-one inside the documentation, with color, title, fields, and footer.
  - `<HomepageFeatures>`: Enterprise capability cards on the home page (Oracle Cloud DB Thin Mode, Web Dashboard, Leveling & Economy, Auto-Moderation).
  - `<BotSimulator>`: Interactive command and bot simulation interface.

---

## 📂 Documentation Tree

```
web/docs/docs/
├── 1-baslangic/                # Getting Started and Basic Tools
│   ├── hakkinda.mdx            # The bot's philosophy and vision
│   ├── kurulum.mdx             # Adding the bot to a server and initial setup
│   └── araclar-ve-istatistik.mdx # System status, avatar, banner, and bot owners
├── 2-yonetim/                  # Server Management System
│   ├── genel.mdx               # Setup panel and interactive menus
│   ├── moderasyon.mdx          # Punishment hierarchy, modpanel, voice moderation, kick, nuke
│   ├── automod.mdx             # Antispam, antilink, antiprofanity, antizalgo, whitelist
│   ├── yetki-yonetimi.mdx      # Command access controls and panel permission matrix
│   ├── veritabani-ayarlari.mdx # 34 independent Oracle DB and Discord channel log toggles
│   └── rol-senkronizasyonu.mdx # Automatic role scan and synchronization
├── 3-ekonomi/                  # Economy and Trade Engine
│   ├── temel.mdx               # Balance, bank, daily reward
│   ├── 2-kazanc.mdx            # Work, fishing, hunting, mining, crime, and begging
│   ├── 3-harcama.mdx           # Market, items, marriage, inventory sale, and transfer
│   └── 4-sans-oyunlari.mdx     # Roulette, blackjack, coin flip, scratch card, high-low
├── 4-seviye/                   # XP and Leveling System
│   ├── genel.mdx               # XP formula, level card, role multipliers
│   └── komutlar.mdx            # Rank, leaderboard, voice leaderboard, rewards, and XP management
├── 5-ozel-sistemler/           # Advanced Community Modules
│   ├── ozel-ses.mdx            # Automatic temporary private voice rooms (JTC)
│   ├── destek.mdx              # Modal support tickets and HTML transcript engine
│   ├── formlar.mdx             # Dynamic application, staff recruitment, and confession forms
│   ├── cekilis-ve-oneriler.mdx # Background giveaway loop and voting suggestion box
│   └── forum-kanallari.mdx     # Automatic forum creation, message sending, and deletion
├── 6-eglence/                  # Fun and Social Interaction
│   ├── etkilesim.mdx           # Hug, slap, kiss, etc. anime interactions
│   └── oyunlar.mdx             # Trivia, 8ball, RPS, dice, memes, animals, and mini tools
├── 7-nsfw/                     # Adult Content (Parody / Fun)
│   └── genel.mdx               # NSFW parody responses and donkey module
├── 8-web-dashboard/            # Web Management Panel
│   ├── genel-bakis.mdx         # Architecture, OAuth2, live statistics charts
│   ├── sunucu-ayarlari.mdx     # Channel mappings, bot prefix, log settings
│   ├── komut-yonetimi.mdx      # Role- and channel-based command permission matrix
│   ├── form-yonetimi.mdx       # Dynamic modal form builder and application review
│   └── denetim-ve-loglar.mdx   # 10 independent audit logs and timeline
└── intro.md                    # Kumiho Bot Architecture and Developer Guide
```

---

## 🚀 Local Development

### 1. Installing Dependencies
```bash
cd web/docs
npm install
```

### 2. Starting the Development Server
```bash
npm run start
```
By default the local server starts at `http://localhost:3000`. Hot-reloading is enabled.

### 3. Static Production Build
```bash
npm run build
```
Static HTML/JS assets are generated in the `build/` folder.
*(Note: Do not run a build directly on the remote server; perform the build in the local environment or the CI/CD pipeline.)*
