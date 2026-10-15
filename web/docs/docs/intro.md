---
sidebar_position: 1
title: Kumiho Bot Dokümantasyonu & Geliştirici Kılavuzu
---

# 🦊 Kumiho Bot Mimarisi ve Geliştirici Kılavuzu

**Kumiho Bot**, modern Discord topluluklarının ihtiyaç duyduğu tüm yönetim, moderasyon, ekonomi, seviye ve özel etkileşim sistemlerini tek çatı altında toplayan yüksek performanslı, asenkron ve açık kaynaklı bir Discord botudur.

Bu dokümantasyon, hem botu sunucusunda barındırmak veya kullanmak isteyen son kullanıcılara hem de botun mimarisini öğrenmek, kod kesitlerini incelemek ve kendi Discord bot projelerine entegre etmek isteyen **yazılımcılara ve yeni başlayan geliştiricilere** hitap edecek şekilde hazırlanmıştır.

---

## 🏛️ Mimari Genel Bakış (Architecture Overview)

Kumiho Bot, `discord.py 2.x` altyapısı üzerine inşa edilmiş olup modüler **Cog** mimarisi ve kurumsal seviye **Oracle Autonomous Database (Thin Mode)** asenkron bağlantı havuzunu kullanır.

```
┌─────────────────────────────────────────────────────────────┐
│                      Discord Gateway                        │
│             (WebSockets: Events, State Updates)             │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                  main.py (Bot Entry Point)                  │
│       • Intents & Sharding   • Asynchronous Setup Hook      │
│       • Cog Loader           • Global Checks & Logging      │
└──────────────┬───────────────────────────────┬──────────────┘
               │                               │
               ▼                               ▼
┌──────────────────────────────┐ ┌─────────────────────────────┐
│     Komut Modülleri (Cogs)    │ │        Çekirdek (Core)      │
│ • Commands/leveling.py       │ │ • core/database.py (Pool)   │
│ • Commands/economy.py        │ │ • core/embed.py (Builder)   │
│ • Commands/moderation.py     │ │ • core/checks.py (Perms)    │
│ • Commands/private_voice.py  │ │ • core/utils.py (Helpers)   │
│ • Commands/tickets.py        │ └──────────────┬──────────────┘
│ • Commands/automod.py        │                │
│ • Commands/forums.py         │                │
│ • Commands/role_sync.py      │                │
│ • Commands/giveaways.py      │                │
│ • Commands/suggestions.py    │                │
│ • Commands/utils.py          │                │
└──────────────┬───────────────┘                │
               │                                │
               └───────────────┬────────────────┘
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
| `Commands/leveling.py` | XP formülü, görsel rank kartı, sesli/yazılı XP, rol çarpanları. | [Commands/leveling.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/leveling.py) |
| `Commands/economy.py` | Cüzdan, banka, toplayıcılık, market, kumar algoritmaları, çiftçilik. | [Commands/economy.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/economy.py) |
| `Commands/administration/moderation.py` | Hiyerarşi kontrollü ceza sistemi (`ban`, `kick`, `warn`, `purge`). | [Commands/administration/moderation.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/administration/moderation.py) |
| `Commands/administration/setup.py` | İnteraktif butonlar ve seçim menüleriyle sunucu kurulum paneli. | [Commands/administration/setup.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/administration/setup.py) |
| `Commands/private_voice.py` | Otomatik açılan ve boşalınca silinen geçici ses kanalları. | [Commands/private_voice.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/private_voice.py) |
| `Commands/tickets.py` | Modal açılır pencereli destek talebi ve HTML transkript sistemi. | [Commands/tickets.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/tickets.py) |
| `Commands/automod.py` | Kayan zaman pencereli antispam, antilink ve küfür filtresi. | [Commands/automod.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/automod.py) |
| `Commands/forums.py` | Forum kanalları oluşturma ve konu yönetimi. | [Commands/forums.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/forums.py) |
| `Commands/role_sync.py` | Üye rolleri taraması, rol önbelleği senkronizasyonu ve log kontrolü. | [Commands/role_sync.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/role_sync.py) |
| `Commands/giveaways.py` | Asenkron zamanlayıcı döngülü çekiliş motoru ve kazanan belirleme. | [Commands/giveaways.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/giveaways.py) |
| `Commands/suggestions.py` | Öneri kutusu, butonlu oylama ve yetkili karar mekanizması. | [Commands/suggestions.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/suggestions.py) |
| `Commands/utils.py` | Sistem istatistikleri, PM2 CPU/RAM takibi, kullanıcı/sunucu bilgisi. | [Commands/utils.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/utils.py) |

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
        # Veritabanı havuzunu başlat
        await self.db.init()
        # Tüm Cog'ları otomatik olarak dinamik yükle
        await self.load_all_cogs()
```

### 2. Veritabanı Bağlantı Havuzu (Connection Pooling)
Her Discord komutunda yeni bir veritabanı bağlantısı açıp kapatmak yüksek gecikmeye (latency) yol açar. Kumiho Bot, `core/database.py` içerisinde [Oracle Async Connection Pool](https://github.com/mrKyrik/foxy-bot/blob/main/core/database.py#L106-L116) kullanır:

```python
# core/database.py içerisinden Oracle Pool başlatma mantığı
# https://github.com/mrKyrik/foxy-bot/blob/main/core/database.py#L106-L116

self.pool = oracledb.create_pool_async(
    user=user,
    password=password,
    dsn=dsn,
    min=2,
    max=20,
    increment=2,
    config_dir=WALLET_DIR,
    wallet_location=WALLET_DIR,
    wallet_password=password
)
```
- Minimum 2 adet hazır açık bağlantı tutulur.
- Yük arttığında otomatik olarak 20 bağlantıya kadar genişler.
- İşlem bittiğinde bağlantı kapatılmaz, havuza iade edilir (`async with self.pool.acquire() as conn`).

---

## 🚀 Kendi Botunu Geliştirenler İçin Çalıştırılabilir Kod

Yeni başlayan geliştiriciler, Kumiho Bot'un mimarisini temel alarak aşağıdaki kodu doğrudan kopyalayıp çalıştırabilirler:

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

# 1. Privileged Gateway Intent'lerini Yapılandır
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="f.", intents=intents, help_command=None)

# 2. Standart Embed Yardımcısı
def create_embed(title: str, description: str, color: int = 0x3498DB) -> discord.Embed:
    embed = discord.Embed(title=title, description=description, color=color)
    embed.set_footer(text="Kumiho Architecture • Minimal Edition")
    return embed

# 3. Örnek Ping / Algoritma Komutu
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

---

Sol taraftaki menüyü kullanarak her bir alt sistemin algoritmasını, veritabanı sorgularını ve doğrudan kaynak kodlarını inceleyebilirsiniz.
