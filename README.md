# 🦊 Kumiho Bot

![Python](https://img.shields.io/badge/Python-3.12-blue?style=for-the-badge&logo=python&logoColor=white)
![Discord.py](https://img.shields.io/badge/discord.py-2.4.0-blue?style=for-the-badge&logo=discord&logoColor=white)
![Oracle](https://img.shields.io/badge/Oracle_DB-Red?style=for-the-badge&logo=oracle&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)

Kumiho is a professional, modular, full-featured Discord bot with advanced features, backed by **Oracle Cloud Autonomous Database**. It has both advanced in-server commands and a modern **Web Dashboard** with which you can manage your server with a single click.

---

## 🌟 Core Features

- **📈 Advanced Leveling System:** Users earn XP as they write messages or stay in voice channels. It offers dynamic role rewards, customizable Rank cards (with background and color support), and voice/text XP multipliers. It can be managed entirely via the Dashboard or interactive Embeds.
- **💰 Comprehensive Economy System:** An advanced virtual economy. Users can earn money (daily, work, fish), get married, buy special items, and interact with each other.
- **🌐 Web Dashboard & API:** Easily manage server settings (level channels, prefix, autoroles) via the browser with a FastAPI-based backend and a React/Vite-based sleek frontend.
- **🛡️ Moderation and Logging:** A detailed logging system that can log all in-server events alongside basic commands such as timeout, kick, and ban.
- **📝 Form & Application System (Forms):** You can create dynamic-button form systems (Approve/Reject/Reply — quoted user-surface button labels) that can be routed to Discord forum channels or log channels. You can schedule form submissions.
- **🎫 Support Tickets:** A fast support system where users can privately contact staff.
- **🎲 Fun & Extras:** Music playback, private voice channels (Private Voice), giveaways, a suggestion system, and more.

---

## 🏗️ Tech Stack

- **Bot Core:** `discord.py` (Python 3.12)
- **Database:** `oracledb` (Oracle Cloud Autonomous Database)
- **Web API:** `FastAPI`, `Uvicorn`
- **Frontend (Panel):** `React`, `Vite`, `Tailwind CSS` (optional)
- **Process Manager:** `PM2` (24/7 hosting on the server)

---

## 🚀 Installation & Running

Because the bot requires Oracle DB, before running it directly it needs Wallet files and correct `.env` configuration.

```bash
# 1. Clone the repository
git clone https://github.com/mrKyrik/foxy-bot.git
cd foxy-bot

# 2. Create a virtual environment (venv) and activate it
python -m venv venv
source venv/bin/activate  # For Windows: venv\Scripts\activate

# 3. Install the dependencies
pip install -r requirements.txt

# 4. Create the .env file (see the template below)
cp .env.example .env

# 5. Set up the Oracle wallet
# Create a folder named 'core/wallet' and extract the contents of the 'Wallet_kumihodb.zip' file in the main directory into it.

# 6. Start the bot (for development)
python main.py

# 7. Start with PM2 (recommended for server environments)
pm2 start main.py --name "Kumiho-Bot" --interpreter python3
pm2 start web/api/main.py --name "Kumiho-API" --interpreter python3
pm2 start npm --name "Kumiho-Dashboard" -- run dev --prefix web/dashboard
```

---

## ⚙️ Environment Variables (.env)

Sample `.env` configuration that must be in the project directory:

```env
# Bot Credentials
DISCORD_TOKEN=your_bot_token_here
OWNER_ID=your_discord_id
STATUS=f.help

# Oracle Database Information
DB_USER=admin
DB_PASSWORD=your_oracle_password
DB_DSN=your_database_dsn_name (e.g.: db_high)
WALLET_LOCATION=./wallet
WALLET_PASSWORD=your_wallet_password

# Web Dashboard (FastAPI & React) OAuth2
CLIENT_ID=your_discord_client_id
CLIENT_SECRET=your_discord_client_secret
JWT_SECRET=a_random_secure_jwt_secret

# URL Settings
VITE_API_URL=http://localhost:8000
VITE_DISCORD_REDIRECT_URI=http://localhost:5173/login
```

---

## 🗂️ Folder Structure

```
foxy-bot/
├── main.py                     # Bot's main entry point (Events, Cogs loaded)
├── requirements.txt            # Python modules
├── Commands/                   # Command modules (Economy, Leveling, Fun, Moderation...)
├── Events/                     # Discord event listeners (on_message, on_member_join...)
├── core/                       # Database and helper classes/functions
│   ├── database.py             # Oracle DB connection pool management
│   └── logger.py               # Console and file logging infrastructure
├── web/                        # Web Dashboard files
│   ├── api/                    # FastAPI backend
│   └── dashboard/              # React (Vite) frontend
└── wallet/                     # (Not in Git) Oracle Autonomous DB wallet files
```

---

## 📋 Important Commands (Prefix: `f.`)

- **Administration:** `f.setup` (Manages all modules via UI), `f.setprefix`
- **Leveling:** `f.rank` (Shows the profile card), `f.toprank` (Leaderboard)
- **Economy:** `f.bal`, `f.daily`, `f.shop`, `f.lb`
- **Music:** `f.play`, `f.stop`, `f.skip`
- **User:** `f.help`, `f.avatar`, `f.ping`

---

## 📄 License

This project was developed privately in collaboration with **Pishi-lab** and **mrKyrik**.
