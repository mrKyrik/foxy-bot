---
sidebar_position: 1
title: Kumiho Bot Dokümantasyonu & Geliştirici Kılavuzu
---

# 🦊 Kumiho Bot Mimarisi ve Geliştirici Kılavuzu

**Kumiho Bot**, modern Discord topluluklarının ihtiyaç duyduğu tüm yönetim, moderasyon, ekonomi, seviye ve özel etkileşim sistemlerini tek çatı altında toplayan yüksek performanslı, asenkron ve açık kaynaklı bir Discord botudur.

Bu dokümantasyon, hem botu sunucusunda barındırmak veya kullanmak isteyen son kullanıcılara hem de botun mimarisini öğrenmek, kod kesitlerini incelemek ve kendi Discord bot projelerine entegre etmek isteyen **yazılımcılara ve yeni başlayan geliştiricilere** hitap edecek şekilde hazırlanmıştır.

---

## 🏛️ Mimari Genel Bakış (Architecture Overview)

Kumiho Bot, `discord.py 2.x` altyapısı üzerine inşa edilmiş olup modüler **Cog** mimarisi, React 19 tabanlı **Web Dashboard** ve kurumsal seviye **Oracle Autonomous Database (Thin Mode)** asenkron bağlantı havuzunu kullanır.

```
┌─────────────────────────────────────────────────────────────┐
│                      Discord Gateway                        │
│             (WebSockets: Events, State Updates)             │
└──────────────┬──────────────────────────────┬───────────────┘
               │                              │
               ▼                              ▼
┌─────────────────────────────┐ ┌─────────────────────────────┐
│  main.py (Bot Entry Point)  │ │  React 19 Web Dashboard     │
│  • Intents & Sharding       │ │  • OAuth2 Authentication    │
│  • Cog Loader & Checks      │ │  • 10 Log Inspection Pages │
└──────────────┬──────────────┘ └─────────────┬───────────────┘
               │                              │
               ▼                              ▼
┌─────────────────────────────┐ ┌─────────────────────────────┐
│   Komut Modülleri (Cogs)    │ │   FastAPI Backend API       │
│ • Commands/leveling.py      │ │ • /api/stats /api/logs      │
│ • Commands/economy.py       │ │ • /api/commands /api/forms  │
│ • Commands/moderation.py    │ └─────────────┬───────────────┘
│ • Commands/tickets.py       │               │
│ • Commands/permissions.py   │               │
│ • Commands/db_settings.py   │               │
└──────────────┬──────────────┘               │
               │                              │
               └───────────────┬──────────────┘
                               ▼
┌─────────────────────────────────────────────────────────────┐
│             Oracle Autonomous Cloud Database                │
│       • Thin Mode (C-kütüphanesiz oracledb driver)          │
│       • Async Connection Pool (min=2, max=20)               │
│       • SQL Translation Engine (_translate_query)           │
└─────────────────────────────────────────────────────────────┘
```

---

## 📂 Dizin Yapısı ve Dosya Atıfları

Projedeki anahtar dosyalar ve GitHub deposundaki konumları:

| Dosya Yolu | Açıklama | GitHub Kaynak Kodu |
|:---|:---|:---:|
| `main.py` | Botun başlangıç noktası, Cog yükleyici ve olay dinleyicileri. | [main.py](https://github.com/mrKyrik/foxy-bot/blob/main/main.py) |
| `core/database.py` | Oracle DB asenkron bağlantı havuzu ve sorgu dönüştürücü. | [core/database.py](https://github.com/mrKyrik/foxy-bot/blob/main/core/database.py#L77-L127) |
| `core/embed.py` | Standartlaştırılmış zengin Discord Embed üreticisi. | [core/embed.py](https://github.com/mrKyrik/foxy-bot/blob/main/core/embed.py) |
| `core/checks.py` | Yetki ve komut erişim doğrulama dekoratörleri (`kumiho_check`). | [core/checks.py](https://github.com/mrKyrik/foxy-bot/blob/main/core/checks.py) |
| `Commands/administration/moderation.py` | Hiyerarşi kontrollü ceza sistemi (`ban`, `kick`, `modpanel`, `vmute`, `nuke`). | [Commands/administration/moderation.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/administration/moderation.py) |
| `Commands/administration/permissions.py` | Slash komut erişim kontrolü, komut aç/kapat, web panel yetki delegasyonu. | [Commands/administration/permissions.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/administration/permissions.py) |
| `Commands/administration/db_settings.py` | 34 granular Oracle Cloud DB log şalteri (`f.db`, `f.dblog`). | [Commands/administration/db_settings.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/administration/db_settings.py) |
| `Commands/administration/settings.py` | Discord metin kanalı log atamaları (`f.log set`). | [Commands/administration/settings.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/administration/settings.py) |
| `Commands/leveling.py` | XP formülü, görsel rank kartı, sesli/yazılı XP, rol çarpanları, `lb_vc`. | [Commands/leveling.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/leveling.py) |
| `Commands/economy.py` | Cüzdan, banka, rulet, blackjack, suç/dilenme, çiftçilik, evlilik sistemi. | [Commands/economy.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/economy.py) |
| `Commands/tickets.py` | Modal açılır pencereli destek talebi, `f.ticket setup/add/remove`, HTML transkript. | [Commands/tickets.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/tickets.py) |
| `Commands/forms.py` | Dinamik başvuru/itiraf formları (`/form_olustur`, `/form_sil`, `/form_mesaji_gonder`). | [Commands/forms.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/forms.py) |
| `Commands/automod.py` | Kayan zaman pencereli antispam, antilink, antiprofanity, antizalgo, whitelist. | [Commands/automod.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/automod.py) |
| `Commands/giveaways.py` | Arka plan çekiliş döngüsü (`f.giveaway start/reroll/end/list`). | [Commands/giveaways.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/giveaways.py) |
| `Commands/suggestions.py` | Öneri kutusu, `f.suggest channel`, oylama ve karar mekanizması. | [Commands/suggestions.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/suggestions.py) |
| `web/dashboard/` | React 19 + Vite Web Yönetim Paneli ve 10 bağımsız denetim günlüğü. | [web/dashboard/](https://github.com/mrKyrik/foxy-bot/blob/main/web/dashboard) |

---

## 🧭 Dokümantasyon Bölümleri Rehberi

- [**1. Başlangıç:**](/baslangic/hakkinda) Kurulum adımları, temel araçlar (`f.ping`, `f.about`, `f.avatar`, `f.banner`, `f.owners`).
- [**2. Yönetim ve Moderasyon:**](/yonetim/genel) İnteraktif kurulum, ceza hiyerarşisi (`f.modpanel`, `f.kick`, `f.ban`, ses moderasyonu, `f.nuke`), AutoMod (antispam, antiprofanity, antizalgo), [Yetki Yönetimi](/yonetim/yetki-yonetimi) ve [Veritabanı Ayarları](/yonetim/veritabani-ayarlari).
- [**3. Ekonomi ve Ticaret:**](/ekonomi/temel) Cüzdan/banka, iş ve toplayıcılık (`f.beg`, `f.crime`, `f.farm`), market ve sosyal ekonomi (`f.marry`, `f.profile`, `f.sell`), [Şans Oyunları](/ekonomi/sans-oyunlari) (`f.roulette`, `f.blackjack`, `f.highlow`, `f.scratch`).
- [**4. Seviye ve XP:**](/seviye/genel) XP formülü, Pillow rank kartı, ses liderlik tablosu (`f.lb_vc`), rol ödülleri ve admin XP yönetimi.
- [**5. Özel Sistemler:**](/ozel-sistemler/ozel-ses) Dinamik geçici ses kanalları (JTC), destek biletleri (`f.ticket`), dinamik formlar (`/form_olustur`), çekilişler ve forum yönetimi.
- [**6. Eğlence ve Sosyal:**](/eglence/etkilesim) Anime etkileşimleri, trivia, 8ball ve 15 genel eğlence komutu.
- [**7. Yetişkin İçerik (NSFW):**](/nsfw/genel) Anti-NSFW troll koruması ve komut tablosu.
- [**8. Web Dashboard:**](/web-dashboard/genel-bakis) React 19 web yönetim paneli, OAuth2 mimarisi, sunucu ayarları, komut matrisi, form yöneticisi ve 10 bağımsız denetim günlüğü.

---

## ⚙️ Botun Arka Plan Çalışma Algoritması

### 1. Asenkron Olay Döngüsü (Event Loop) ve Gateway Dinleme
Discord botları WebSocket protokolü aracılığıyla Discord Gateway'e bağlı kalır. Gelen her paket (örneğin bir mesaj atılması, birinin ses kanalına girmesi veya bir butona tıklanması) `asyncio` tabanlı bir olay olarak karşılanır:

```python
# main.py içerisinden olay döngüsü ve bot yükleme örneği
# https://github.com/mrKyrik/foxy-bot/blob/main/main.py

class KumihoBot(commands.AutoShardedBot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.voice_states = True
        super().__init__(
            command_prefix="f.",
            intents=intents,
            help_command=None
        )
        self.db = Database()

    async def setup_hook(self) -> None:
        await self.db.init()
        await self.load_all_cogs()
```

### 2. Veritabanı Bağlantı Havuzu (Connection Pooling)
Kumiho Bot, `core/database.py` içerisinde [Oracle Async Connection Pool](https://github.com/mrKyrik/foxy-bot/blob/main/core/database.py#L106-L116) kullanır:
- Minimum 2 adet hazır açık bağlantı tutulur.
- Yük arttığında otomatik olarak 20 bağlantıya kadar genişler.
- İşlem bittiğinde bağlantı kapatılmaz, havuza iade edilir (`async with self.pool.acquire() as conn`).

---

## 🚀 Kendi Botunu Geliştirenler İçin Çalıştırılabilir Kod

```python
"""
minimal_bot.py
Kumiho Bot mimarisini temel alan, çalıştırılabilir minimal Discord bot örneği.
Gereksinimler: pip install discord.py python-dotenv
"""

import asyncio
import os
import discord
from discord.ext import commands

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="f.", intents=intents, help_command=None)

def create_embed(title: str, description: str, color: int = 0x3498DB) -> discord.Embed:
    embed = discord.Embed(title=title, description=description, color=color)
    embed.set_footer(text="Kumiho Architecture • Minimal Edition")
    return embed

@bot.command(name="ping")
async def ping(ctx: commands.Context):
    """Botun Discord WebSocket gecikmesini ölçer."""
    latency_ms = round(bot.latency * 1000, 2)
    embed = create_embed(
        title="🏓 Pong!",
        description=f"WebSocket Gecikmesi: **{latency_ms} ms**",
        color=0x2ECC71 if latency_ms < 150 else 0xE74C3C
    )
    await ctx.send(embed=embed)

@bot.event
async def on_ready():
    print(f"✅ Bot {bot.user} olarak giriş yaptı! Prefix: f.")

if __name__ == "__main__":
    TOKEN = os.getenv("DISCORD_TOKEN", "BURAYA_BOT_TOKENINIZI_YAZIN")
    if TOKEN == "BURAYA_BOT_TOKENINIZI_YAZIN":
        print("Lütfen geçerli bir Discord bot tokenı girin!")
    else:
        bot.run(TOKEN)
```
