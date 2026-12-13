# Development Report: Comprehensive Documentation and Architectural Revision of the Kumiho Bot

**Date and Time:** October 16, 2026, 01:05:00 (+03:00)  
**Commit Reference:** `913c579`  
**Scope:** Comprehensive Revision of the Documentation Portal (Docusaurus), Addition of Missing Modules, Codebase Excerpts, Algorithm Analyses, DiscordEmbed Visual Previews, BotSimulator Integration, GitHub Citation Links and Runnable Code Examples

---

## 1. Overview and Problem Definition
Many pages in the existing documentation portal (`web/docs/docs`) were empty or consisted of superficial templates (files such as `2-yonetim/genel.md`, `4-seviye/genel.md`, `7-nsfw/genel.md` were empty; the `Commands/forums.py`, `Commands/role_sync.py` and `Commands/utils.py` modules were never documented). In addition, the `DiscordEmbed` component was imported in 16 different files but never called in page content, and the rich Discord Embed designs the bot sends to users were not visualized.

In line with user requirements (`/plan /goal/boost`):
1. All documentation was reviewed from start to finish and equipped with verified excerpts taken directly from the real codebase (`Commands/`, `core/`, `main.py`).
2. How the code works in the background (Oracle DB Thin Mode async pool, `_translate_query` engine, 4-second sliding-window antispam, 6-stage `can_moderate` role hierarchy, quadratic level curve, cumulative XP boost multipliers, temporary voice channel state machine, Base64-embedded HTML transcript engine) was explained in detail.
3. Instead of plain text or code alone, **the algorithm next to the embed part of the code** was explained, and visual output was modeled by placing `<DiscordEmbed>` components for all key features.
4. Interactive `<BotSimulator>` scenarios were added to the `3-ekonomi/temel.mdx` and `6-eglence/oyunlar.mdx` pages so live command tests can be performed.
5. Standalone `.mdx` pages were created for all missing modules (`Commands/utils.py`, `Commands/role_sync.py`, `Commands/forums.py`).
6. Direct file paths were given and 111 deep links (`https://github.com/mrKyrik/foxy-bot/blob/main/...#L...`) were added that beam to the relevant code lines of the GitHub repository when clicked, and all line boundaries were verified.
7. Standalone, complete Python Cog code that new developers can copy-paste and run directly in their own bots was placed in every section.

---

## 2. Revised and Added Documentation Files

| File Path | Status | Main Topics, Algorithms and Components Covered |
|:---|:---:|:---|
| `web/docs/docs/intro.md` | Renewed | Overall bot architecture, Discord Gateway, Sharding, Oracle DB async pool, file citation table covering all modules and a minimal runnable bot template. |
| `web/docs/docs/1-baslangic/hakkinda.mdx` | Renewed | Rationale for choosing Oracle Autonomous DB Thin Mode, `_translate_query` dynamic SQL translator, MERGE INTO structure, async pool management code and `<DiscordEmbed>` architectural status. |
| `web/docs/docs/1-baslangic/kurulum.mdx` | Renewed | Privileged Gateway Intents, `.env` variables, WSL & PM2 run instructions, `f.setup` panel and `<DiscordEmbed>` setup view. |
| `web/docs/docs/1-baslangic/araclar-ve-istatistik.mdx` | **Newly Added** | `Commands/utils.py` module: `f.ping` WebSocket latency, `f.about` async CPU/RAM monitoring of PM2 processes (Kumiho-Bot, Kumiho-API, Kumiho-Dashboard) via `psutil`, `f.userinfo`, `f.avatar`, `<DiscordEmbed>` previews and a standalone hardware tracking Cog. |
| `web/docs/docs/2-yonetim/genel.mdx` | Converted to MDX | 6-stage `can_moderate` hierarchy algorithm, dual-layer logging (Discord Embed + Web Dashboard Timeline), `<DiscordEmbed>` mod log card and a secure moderation Cog. |
| `web/docs/docs/2-yonetim/ayarlar.mdx` | Renewed | `f.setup` module, `make_callback` bidirectional sync switch algorithm, `quick_setup` category/channel setup, `<DiscordEmbed>` and a settings Cog with dynamic buttons. |
| `web/docs/docs/2-yonetim/moderasyon.mdx` | Renewed | `ban`, `unban`, `timeout`, `warn`, `warns`, `clearwarn`, filtered `purge` engine, `<DiscordEmbed>` visual cards for each punishment type and a standalone cleanup Cog. |
| `web/docs/docs/2-yonetim/automod.mdx` | Newly Added | 4-second sliding window antispam algorithm, `cleanup_spam_history` memory cleaner, regex antilink/invite filters, `<DiscordEmbed>` violation warnings and a standalone antispam Cog. |
| `web/docs/docs/2-yonetim/rol-senkronizasyonu.mdx` | **Newly Added** | `Commands/role_sync.py` module: `f.sync_roles`, `mod_role_on` switch check from the `db_log_settings` table, Oracle DB caching of `users_cache` and `roles_cache`, `<DiscordEmbed>` sync card and a standalone role cache Cog. |
| `web/docs/docs/3-ekonomi/temel.mdx` | Renewed | Oracle DB atomic wallet/bank transfer queries, `f.balance`, `f.deposit`, `f.withdraw`, special title perk, `<DiscordEmbed>` wallet/bank cards, interactive `<BotSimulator>` and an atomic bank Cog. |
| `web/docs/docs/3-ekonomi/2-kazanc.mdx` | Renewed | `f.daily`, `f.work` salary and item boost (`lucky_gem` +25%, `bank_card` +15%) multipliers, weighted gathering loot tables (`f.mine`, `f.fish`, `f.hunt`), `f.farm` farming lifecycle, `<DiscordEmbed>` earning cards and a loot Cog. |
| `web/docs/docs/3-ekonomi/3-harcama.mdx` | Renewed | Market catalog, single-item (`NON_STACKABLE`) check, purchase verification steps, robbery-preventing `padlock` shield, `<DiscordEmbed>` market/inventory cards and a market Cog. |
| `web/docs/docs/3-ekonomi/4-sans-oyunlari.mdx` | Renewed | `slots` symbol weights and `clover` +10% earning boost, `blackjack` flexible Ace (11/1) reduction algorithm and dealer AI, `rob` shield and penalty algorithm, `<DiscordEmbed>` jackpot/victory cards and a working slot machine Cog. |
| `web/docs/docs/4-seviye/genel.mdx` | Converted to MDX | Quadratic Level Formula ($100 \\times \\text{level}^2 + 100$), Level Goals, Role Multipliers / XP Boost cumulative multiplication, 60s anti-spam cooldown, voice activity eligibility (`is_eligible`) check, `<DiscordEmbed>` level-up congratulation and a level system Cog. |
| `web/docs/docs/4-seviye/komutlar.mdx` | Renewed | `f.rank` Pillow image generation, `f.level rank_bg` web upload UUID token and GC cleanup query, `f.leaderboard` pagination and the **"Find Me"** $O(1)$ page-jump algorithm (`user_index // per_page`), `f.level multiplier` commands, `<DiscordEmbed>` rank/boost cards and a paginated leaderboard Cog. |
| `web/docs/docs/5-ozel-sistemler/ozel-ses.mdx` | Renewed | Dynamic temporary voice room 7-stage lifecycle, category 50-channel limit guarantee, 10-minute / 2 rename rate limit protection (`_rename_history`), automatic room deletion, `<DiscordEmbed>` room control panel and a temporary voice Cog. |
| `web/docs/docs/5-ozel-sistemler/destek.mdx` | Renewed | Ticket lifecycle, 3 active ticket limit, permanent HTML transcript engine (`generate_html_transcript`) embedding Base64 images directly, Ghost Ticket Cleaner, `<DiscordEmbed>` ticket panels and a modal ticket Cog. |
| `web/docs/docs/5-ozel-sistemler/formlar.mdx` | Renewed | 4 different form types (Standard, Auto-Role, Registration, Confession broadcast), motivated approve/reject mechanism with `ReasonModal`, `<DiscordEmbed>` review card and a working application Cog. |
| `web/docs/docs/5-ozel-sistemler/forum-kanallari.mdx` | **Newly Added** | `Commands/forums.py` module: `f.forum` setup menu (`ForumSetupView`), opening a forum channel with `f.forum_olustur`, starting a topic/thread with `f.forum_mesaj`, `<DiscordEmbed>` panel and a standalone forum Cog. |
| `web/docs/docs/5-ozel-sistemler/cekilis-ve-oneriler.mdx` | Newly Added | Giveaway engine with a 10-second task loop (`@tasks.loop`), `parse_duration` duration parser, suggestion voting and decision mechanism, `<DiscordEmbed>` active giveaway and suggestion cards, standalone giveaway Cog. |
| `web/docs/docs/6-eglence/etkilesim.mdx` | Renewed | Social anime actions, Nekos.best and Otakugifs REST API integration and Giphy fallbacks, `MemberSelectView` menu, `<DiscordEmbed>` interaction card and a reaction Cog. |
| `web/docs/docs/6-eglence/oyunlar.mdx` | Renewed | 8ball answer pool, Rock-Paper-Scissors winning matrix, Trivia question engine, `<DiscordEmbed>` game cards, interactive `<BotSimulator>` and a mini games Cog. |
| `web/docs/docs/7-nsfw/genel.mdx` | Converted to MDX | Troll anti-NSFW philosophy (`HORNY_DONKEY_QUOTES`), Discord ToS age-restricted channel check for developers (`ctx.channel.is_nsfw()`), `<DiscordEmbed>` troll/security warnings and a safe age-gated Cog example. |

---

## 3. Verification and Test Record
- **JSX & MDX Tag Balance Test:** All `<DiscordEmbed>` and `<BotSimulator>` tags in 22 MDX files were audited with a Python parser script. Zero tag imbalance (`Unbalanced tags: 0`) and zero unused imports (`Unused imports: 0`) were confirmed.
- **Local Markdown Link Verification:** 78 internal links were scanned and 0 broken links (`Broken local links: 0`) were found.
- **GitHub Link and Line Number Verification:** The 111 GitHub source code links in the documentation were cross-matched with the physical files in the project (`Commands/`, `core/`, `main.py`). All file paths and line boundaries were verified (with 100% success).
