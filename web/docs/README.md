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
├── 1-baslangic/                # Başlangıç ve Temel Araçlar
│   ├── hakkinda.mdx            # Botun felsefesi ve vizyonu
│   ├── kurulum.mdx             # Botu sunucuya ekleme ve ilk ayarlar
│   └── araclar-ve-istatistik.mdx # Sistem durumu, avatar, banner ve bot sahipleri
├── 2-yonetim/                  # Sunucu Yönetim Sistemi
│   ├── genel.mdx               # Setup paneli ve interaktif menüler
│   ├── moderasyon.mdx          # Ceza hiyerarşisi, modpanel, ses moderasyonu, kick, nuke
│   ├── automod.mdx             # Antispam, antilink, antiprofanity, antizalgo, whitelist
│   ├── yetki-yonetimi.mdx      # Komut erişim kontrolleri ve panel yetki matrisi
│   ├── veritabani-ayarlari.mdx # 34 bağımsız Oracle DB ve Discord kanal log şalteri
│   └── rol-senkronizasyonu.mdx # Otomatik rol taraması ve senkronizasyon
├── 3-ekonomi/                  # Ekonomi ve Ticaret Motoru
│   ├── temel.mdx               # Bakiye, banka, günlük ödül
│   ├── 2-kazanc.mdx            # Çalışma, balıkçılık, avcılık, madencilik, suç ve dilenme
│   ├── 3-harcama.mdx           # Market, eşyalar, evlilik, envanter satışı ve transfer
│   └── 4-sans-oyunlari.mdx     # Rulet, blackjack, yazı-tura, kazı-kazan, high-low
├── 4-seviye/                   # XP ve Seviye Sistemi
│   ├── genel.mdx               # XP formülü, seviye kartı, rol çarpanları
│   └── komutlar.mdx            # Rank, liderlik tablosu, ses liderliği, ödül ve XP yönetimi
├── 5-ozel-sistemler/           # Gelişmiş Topluluk Modülleri
│   ├── ozel-ses.mdx            # Otomatik geçici özel ses odaları (JTC)
│   ├── destek.mdx              # Modal destek biletleri ve HTML transkript motoru
│   ├── formlar.mdx             # Dinamik başvuru, yetkili alım ve itiraf formları
│   ├── cekilis-ve-oneriler.mdx # Arka plan çekiliş döngüsü ve oylamalı öneri kutusu
│   └── forum-kanallari.mdx     # Otomatik forum oluşturma, mesaj gönderme ve silme
├── 6-eglence/                  # Eğlence ve Sosyal Etkileşim
│   ├── etkilesim.mdx           # Sarıl, tokatla, öp vb. anime etkileşimleri
│   └── oyunlar.mdx             # Trivia, 8ball, RPS, zar, meme, hayvan ve mini araçlar
├── 7-nsfw/                     # Yetişkin İçerik (Parodi / Eğlence)
│   └── genel.mdx               # NSFW parodi yanıtları ve donkey modülü
├── 8-web-dashboard/            # Web Yönetim Paneli
│   ├── genel-bakis.mdx         # Mimari, OAuth2, canlı istatistik grafikleri
│   ├── sunucu-ayarlari.mdx     # Kanal eşleştirmeleri, bot prefixi, log ayarları
│   ├── komut-yonetimi.mdx      # Rol ve kanal bazlı komut izin matrisi
│   ├── form-yonetimi.mdx       # Dinamik modal formu oluşturucu ve başvuru değerlendirme
│   └── denetim-ve-loglar.mdx   # 10 bağımsız denetim günlüğü ve zaman çizelgesi
└── intro.md                    # Kumiho Bot Mimarisi ve Geliştirici Kılavuzu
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
