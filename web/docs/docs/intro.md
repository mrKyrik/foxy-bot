---
sidebar_position: 1
title: Kumiho Bot Documentation & Developer Guide
---

# 🦊 Kumiho Bot Architecture and Developer Guide

**Kumiho Bot** is a high-performance, async, open-source Discord bot that brings together all the management, moderation, economy, leveling, and special interaction systems modern Discord communities need, under a single roof.

This documentation is prepared to address both end users who want to host or use the bot on their server, and **software developers and newcomers** who want to learn the bot's architecture, examine code sections, and integrate it into their own Discord bot projects.

---

## 🏛️ Architecture Overview

Kumiho Bot is built on the `discord.py 2.x` infrastructure and uses a modular **Cog** architecture, a React 19-based **Web Dashboard**, and an enterprise-grade **Oracle Autonomous Database (Thin Mode)** async connection pool.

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
│   Command Modules (Cogs)    │ │   FastAPI Backend API       │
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
│       • Thin Mode (C-library-free oracledb driver)          │
│       • Async Connection Pool (min=2, max=20)               │
│       • SQL Translation Engine (_translate_query)           │
└─────────────────────────────────────────────────────────────┘
```

---

## 📂 Directory Structure and File References

The key files in the project and their locations in the GitHub repository:

| File Path | Description | GitHub Source Code |
|:---|:---|:---:|
| `main.py` | The bot's entry point, Cog loader, and event listeners. | [main.py](https://github.com/mrKyrik/foxy-bot/blob/main/main.py) |
| `core/database.py` | Oracle DB async connection pool and query translator. | [core/database.py](https://github.com/mrKyrik/foxy-bot/blob/main/core/database.py#L77-L127) |
| `core/embed.py` | Standardized rich Discord Embed producer. | [core/embed.py](https://github.com/mrKyrik/foxy-bot/blob/main/core/embed.py) |
| `core/checks.py` | Permission and command-access verification decorators (`kumiho_check`). | [core/checks.py](https://github.com/mrKyrik/foxy-bot/blob/main/core/checks.py) |
| `Commands/administration/moderation.py` | Hierarchy-controlled punishment system (`ban`, `kick`, `modpanel`, `vmute`, `nuke`). | [Commands/administration/moderation.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/administration/moderation.py) |
| `Commands/administration/permissions.py` | Slash command access control, command enable/disable, web panel permission delegation. | [Commands/administration/permissions.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/administration/permissions.py) |
| `Commands/administration/db_settings.py` | 34 granular Oracle Cloud DB log toggles (`f.db`, `f.dblog`). | [Commands/administration/db_settings.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/administration/db_settings.py) |
| `Commands/administration/settings.py` | Discord text channel log assignments (`f.log set`). | [Commands/administration/settings.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/administration/settings.py) |
| `Commands/leveling.py` | XP formula, visual rank card, voice/text XP, role multipliers, `lb_vc`. | [Commands/leveling.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/leveling.py) |
| `Commands/economy.py` | Wallet, bank, roulette, blackjack, crime/begging, farming, marriage system. | [Commands/economy.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/economy.py) |
| `Commands/tickets.py` | Support request with a modal popup, `f.ticket setup/add/remove`, HTML transcript. | [Commands/tickets.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/tickets.py) |
| `Commands/forms.py` | Dynamic application/confession forms (`/form_olustur`, `/form_sil`, `/form_mesaji_gonder`). | [Commands/forms.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/forms.py) |
| `Commands/automod.py` | Sliding-time-window antispam, antilink, antiprofanity, antizalgo, whitelist. | [Commands/automod.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/automod.py) |
| `Commands/giveaways.py` | Background giveaway loop (`f.giveaway start/reroll/end/list`). | [Commands/giveaways.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/giveaways.py) |
| `Commands/suggestions.py` | Suggestion box, `f.suggest channel`, voting and decision mechanism. | [Commands/suggestions.py](https://github.com/mrKyrik/foxy-bot/blob/main/Commands/suggestions.py) |
| `web/dashboard/` | React 19 + Vite Web Management Panel and 10 independent audit logs. | [web/dashboard/](https://github.com/mrKyrik/foxy-bot/blob/main/web/dashboard) |

---

## 🧭 Documentation Sections Guide

- [**1. Getting Started:**](/baslangic/kurulum) Installation steps, basic tools (`f.ping`, `f.about`, `f.avatar`, `f.banner`, `f.owners`).
- [**2. Administration and Moderation:**](/yonetim/genel) Interactive setup, punishment hierarchy (`f.modpanel`, `f.kick`, `f.ban`, voice moderation, `f.nuke`), AutoMod (antispam, antiprofanity, antizalgo), [Permission Management](/yonetim/yetki-yonetimi), [Database Settings](/yonetim/veritabani-ayarlari), and [Logic Flows](/yonetim/flows) event automations.
- [**3. Economy and Trade:**](/ekonomi/temel) Wallet/bank, work and gathering (`f.beg`, `f.crime`, `f.farm`), market and social economy (`f.marry`, `f.profile`, `f.sell`), [Games of Chance](/ekonomi/sans-oyunlari) (`f.roulette`, `f.blackjack`, `f.highlow`, `f.scratch`).
- [**4. Leveling and XP:**](/seviye/genel) XP formula, Pillow rank card, voice leaderboard (`f.lb_vc`), role rewards, and admin XP management.
- [**5. Special Systems:**](/ozel-sistemler/ozel-ses) Dynamic temporary voice channels (JTC), support tickets (`f.ticket`), dynamic forms (`/form_olustur`), giveaways, and forum management.
- [**6. Fun and Social:**](/eglence/etkilesim) Anime interactions, trivia, 8ball, and 15 general fun commands.
- [**7. Adult Content (NSFW):**](/nsfw/genel) Anti-NSFW troll protection and command table.
- [**8. Web Dashboard:**](/web-dashboard/genel-bakis) React 19 web management panel, OAuth2 architecture, server settings, command matrix, form manager, and 10 independent audit logs.

---

## ⚙️ The Bot's Background Working Algorithm

### 1. Async Event Loop (Event Loop) and Gateway Listening
Discord bots stay connected to the Discord Gateway via the WebSocket protocol. Every incoming packet (for example a message being sent, someone joining a voice channel, or a button being clicked) is received as an event based on `asyncio`:

```python
# Event loop and bot loading example from main.py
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

### 2. Database Connection Pooling
Kumiho Bot uses the [Oracle Async Connection Pool](https://github.com/mrKyrik/foxy-bot/blob/main/core/database.py#L106-L116) inside `core/database.py`:
- A minimum of 2 ready open connections are kept.
- It automatically expands up to 20 connections as load increases.
- When the transaction finishes, the connection is not closed; it is returned to the pool (`async with self.pool.acquire() as conn`).

---

## 🚀 Runnable Code for Those Building Their Own Bot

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
