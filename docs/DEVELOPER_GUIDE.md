# 🦊 Kumiho Bot & Web Dashboard — Developer Directive and Roadmap

This document is the **end-to-end standard operating directive** to be followed when adding a new command or feature to the **Kumiho Discord Bot**, **Oracle Cloud Autonomous Database**, **FastAPI Web API** and **React Dashboard** ecosystem.

Following the steps in this directive in order is mandatory so that all developments are sustainable, secure, testable and documented.

---

## 🏛️ 1. Architectural Overview

The Kumiho project consists of 4 main layers:

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           KUMIHO EKOSİSTEMİ                             │
├───────────────────┬───────────────────┬─────────────────────────────────┤
│ 1. Discord Bot    │ 2. Web API        │ 3. Web Dashboard                │
│    (discord.py)   │    (FastAPI)      │    (React + Vite + TailwindCSS) │
├───────────────────┴───────────────────┴─────────────────────────────────┤
│                  4. Oracle Cloud Autonomous Database                    │
│                     (Thin Mode + Connection Pool)                       │
└─────────────────────────────────────────────────────────────────────────┘
```

- **Discord Bot (`Commands/`, `core/`, `main.py`)**: Manages Discord user interactions with the `f.` prefix and rich Embed/UI components, processes events and logs them to Oracle DB.
- **Web API (`web/api/main.py`)**: The REST API bridge between the Dashboard and the database; it provides authorization checks and data exchange.
- **Web Dashboard (`web/dashboard/`)**: The web interface where server administrators manage command permissions, logs and forms.
- **Oracle DB (`core/database.py`)**: The Oracle Autonomous Cloud Database where live data is stored (Thin Mode). Frequently queried channel, role and user information is synchronized in cache tables.

---

## 🗺️ 2. Standard Development Lifecycle (8 Stages)

When a command or feature is developed, the following **8-stage lifecycle** must be completed without omission:

```
[1. Tasarım & Cog] ➔ [2. Yetkilendirme] ➔ [3. Docstring & Embed] ➔ [4. Oracle DB & DDL]
       │
       ▼
[5. Web Panel]     ➔ [6. Interaction & UI] ➔ [7. Test & Doğrulama] ➔ [8. Rapor & Git]
```

---

### 📌 Stage 1: Command Design and Category Standard

The default command interface is the classic prefix (`f.`, see `main.py`: `Bot(command_prefix="f.", ...)`); `f.help` is not a separate Cog command but the special `MyHelp` help class inside `main.py`. New commands are written with the prefix. **Exceptions (existing code):** `Commands/administration/permissions.py` consists entirely of slash commands (`/yetki`, `/komut-kapat`, `/komut-ac`, `/panel-yetki`) and `Commands/forms.py` has a mixed structure (`f.form` prefix group + `/form_olustur`, `/form_sil`, `/form_mesaji_gonder` slash commands). When adding a slash command, follow the pattern in these two files; do not apply the general rule to new prefix commands.

The file and category of the command to be added must match its purpose exactly:

| Directory / File | Category (`category`) | Category Emoji (`category_emoji`) | Command and Feature Types |
|---|---|---|---|
| `Commands/administration/moderation.py` | `Moderasyon` | 🔨 | `f.kick`, `f.ban`, `f.unban`, `f.softban`, `f.timeout`/`f.untimeout`, `f.purge`, `f.slowmode`, `f.warn`/`f.warns`/`f.clearwarn`, voice moderation (`f.vmute`…`f.vmove`), `f.create_channel`/`f.delete_channel`/`f.nuke`, `f.modlogs`, `f.modpanel` |
| `Commands/automod.py` | `Moderasyon` | 🛡️ | `f.automod` group: `antilink`, `antispam`, `antiprofanity`, `antizalgo`, `whitelist add/remove` instructions |
| `Commands/administration/setup.py` | `Yönetim ve Ayarlar` | ⚙️ | `f.setup` quick setup wizard (`SetupMainView` and sub-panel views) |
| `Commands/administration/settings.py` | `Yönetim ve Ayarlar` | ⚙️ | `f.log` group: `set` + `text`/`voice`/`mod`/`server`/`warn`/`ticket`/`app`/`invite`/`role` subgroups |
| `Commands/administration/db_settings.py`| `Yönetim ve Ayarlar` | ⚙️ | `f.db` group (same subgroup tree as `f.log`) + `f.dblog` |
| `Commands/owner.py` | `Yönetim ve Ayarlar` | ⚙️ | `f.givemoney`, `f.takemoney`, `f.ecoban`, `f.ecounban`, `f.botban`, `f.botunban`, `f.sync` — authorization is provided by the Cog `cog_check`, not `@kumiho_check` |
| `Commands/role_sync.py` | `Yönetim ve Ayarlar` | ⚙️ | `f.sync_roles` |
| `Commands/forums.py` | `Yönetim ve Ayarlar` | ⚙️ | `f.forum` group: `forum_olustur`, `forum_mesaj`, `forum_sil` |
| `Commands/administration/permissions.py`| `Yetkilendirme` | 🛡️ | **No prefix command** — slash: `/yetki ekle/kaldir/listele`, `/komut-kapat`, `/komut-ac`, `/panel-yetki ekle/sil/listele` |
| `Commands/economy.py` | `Gelişim ve Ekonomi` | 💰 | `f.balance` (`bal`/`wallet`), `f.deposit`, `f.withdraw`, `f.daily`, `f.work`, production (`fish`/`hunt`/`mine`/`farm`), `f.shop`/`buy`/`sell`, games, `f.pay`, `f.profile`, `f.leaderboard`, `f.perk` group |
| `Commands/leveling.py` | `Gelişim ve Ekonomi` | ⭐ | `f.rank`, `f.level` group (reward/multiplier/ignore/channel/xp-rate/rank_bg/rank_color, `add`/`remove` XP), `f.leaderboard_xp`, `f.leaderboard_voice` |
| `Commands/tickets.py` | `Destek ve İletişim` | 🎫 | `f.ticket` group: `setup`, `add`, `remove` |
| `Commands/forms.py` | `Başvuru ve Formlar` | 📝 | `f.form` prefix group + slash `/form_olustur`, `/form_sil`, `/form_mesaji_gonder` |
| `Commands/private_voice.py` | `Özel Ses Odaları` | 🎙️ | `f.oda-kurulum` (temporary private voice room panel setup) |
| `Commands/fun.py` | `Eğlence ve Araçlar` | 🎮 | Mini games and fun commands, `f.rage` group; `f.say` is owner-only |
| `Commands/nsfw.py` | `Eğlence ve Araçlar` | 🔞 | `f.nsfw` group: `bdsm`, `hentai`, `feet`, `rule34` |
| `Commands/utils.py` | `Genel Araçlar` | 🔧 | `f.ping`, `f.owners`, `f.banner`, `f.avatar`, `f.about`, `f.userinfo` (there is no server-info command) |
| `Commands/suggestions.py` | `Genel Araçlar` | 💡 | `f.suggest` group: `channel`, `approve`, `deny`, `consider` |
| `Commands/giveaways.py` | `Genel Araçlar` | 🎉 | `f.giveaway` group: `start`, `end`, `reroll`, `list` |

#### Cog Definition Standard
```python
class Moderation(commands.Cog):
    category = "Moderasyon"
    category_emoji = "🔨"

    def __init__(self, bot):
        self.bot = bot
```

---

### 📌 Stage 2: Centralized Authorization (`core.checks`)

Every command must be protected with the `@kumiho_check` decorator, which works in sync with the Web Panel:

```python
from core.checks import kumiho_check

@commands.command()  # komut adı fonksiyon adından gelir: f.warn
@kumiho_check("owner")  # 'owner' veya 'public' (parametre adı: default_access)
async def warn(self, ctx, member: discord.Member, *, reason: str = "Belirtilmedi"):
    ...
```

- **`default_access="public"`**: General commands any user can run (e.g.: `f.rank`, `f.help`, `f.daily`).
- **`default_access="owner"`**: Management commands only Administrators and the Server Owner can run by default (e.g.: `f.ban`, `f.setup`, `f.modpanel`).
- **Slash commands**: In commands defined with `app_commands`, `from core.checks import kumiho_app_check` and `@kumiho_app_check("owner")` are used instead of the prefix decorator (see `Commands/forms.py`). Note: `Commands/administration/permissions.py` uses `@kumiho_check` in its slash commands as an exception.
- **Exceptions**: `Commands/owner.py` provides its authorization with the Cog `cog_check`; the `f.level add`/`remove` (XP) commands in `Commands/leveling.py` use `@commands.has_permissions(administrator=True)`. In new commands, follow the default `@kumiho_check` pattern.
- **Web Panel Compatibility**: If the server owner or an admin grants a special permission to a role from the panel (`CommandManagementPage`) or completely disables the command (`is_enabled = 0`), `@kumiho_check` automatically reads the database and enforces this rule.

---

### 📌 Stage 3: Docstring and Custom Embed Design Standard (`EmbedBuilder`)

1. **Docstring Standard**: Mandatory for the interactive `f.help` menu and the Web API command registry.
2. **Custom Embed Standard**: Every function and command must respond with a stylish and consistent Discord Embed using `core.embed.EmbedBuilder` instead of plain text.

#### Example Docstring and Embed Usage:
```python
from core.embed import EmbedBuilder

@commands.command(name="balance", aliases=["bal", "wallet"])
@kumiho_check("public")
async def balance(self, ctx, member: discord.Member = None):
    """
    Kullanıcının cüzdan ve banka bakiyesini gösterir.

    Kullanım:
      f.balance [@Kullanıcı]
      f.bal

    Örnekler:
      f.balance
      f.bal @Ahmet
    """
    target = member or ctx.author
    # ... bakiye sorgusu ...
    
    # Not: EmbedBuilder.__init__ yalnızca title/description/color alır;
    # timestamp için set_timestamp() zincirlenir (bkz. core/embed.py).
    embed = EmbedBuilder(
        title=f"💰 {target.display_name} — Bakiye Bilgisi",
        description="Aşağıda güncel hesap bakiyeniz yer almaktadır.",
        color=discord.Color.gold(),
    ).set_timestamp(ctx.message.created_at)
    embed.add_field(name="💵 Cüzdan", value="`1,500 🪙`", inline=True)
    embed.add_field(name="🏦 Banka", value="`10,000 🪙`", inline=True)
    embed.set_footer(text=f"Sorgulayan: {ctx.author}", icon_url=ctx.author.display_avatar.url)
    
    await ctx.send(embed=embed.build())
```

---

### 📌 Stage 4: Oracle DB, DDL and Logging Standard

1. **Oracle Thin Mode**: All queries are executed via `core.database.Database` (`self.bot.db`).
2. **Query Rules**:
   - Parameters are given with the `?` placeholder.
   - `FETCH FIRST N ROWS ONLY` is used for pagination.
   - The `level` column is quoted as `"LEVEL"`.
3. **New Table and Schema Changes (DDL)**:
   - If a new table is required, it must be defined in Oracle-compatible DDL format (`NUMBER GENERATED BY DEFAULT AS IDENTITY`, `VARCHAR2`, `TIMESTAMP`) in `core/database.py` or inside `on_ready`.
4. **Logging (`log_admin_event` & `log_db_event`)**:
   - Management actions: `await self.bot.db.log_admin_event(guild_id, admin_id, action_type, target_id, reason)`
   - General events: `await self.bot.db.log_db_event(guild_id, event_type, setting_key, user_id, details, channel_id)`

---

### 📌 Stage 5: Web Panel & Registry Synchronization

When the bot starts (`main.py on_ready`), it automatically registers prefix commands in the `bot_commands_registry` table (`bot.walk_commands()`; slash/`app_commands` commands are not included in this walk):
- **`command_name`**: Command name (e.g.: `balance`)
- **`category`**: Cog category (e.g.: `Gelişim ve Ekonomi`)
- **`description`**: First-line docstring description
- **`default_access`**: `public` or `owner`

In this way, the **"Command Management"** page on the Web Dashboard is automatically updated.

---

### 📌 Stage 6: Discord UI Interactions (Interaction Timeout & Rate Limit)

> [!IMPORTANT]
> **3-Second Rule (Defer First)**: If no response is received within 3 seconds to button, menu or modal responses, the Discord API gives an `Interaction Failed` error.
> `await interaction.response.defer(ephemeral=True/False)` must be run on the **first line** of all interaction callbacks involving a database query or API call!

```python
class MyCustomButton(discord.ui.Button):
    async def callback(self, interaction: discord.Interaction):
        # 1. HEMEN ZAMAN AŞIMINI ENGELLE
        await interaction.response.defer(ephemeral=True)

        # 2. Asenkron DB veya API işlemini yap
        data = await self.view.bot.db.fetchone("SELECT * FROM ...", str(interaction.guild_id))

        # 3. Sonucu gönder veya mesajı güncelle
        await interaction.edit_original_response(content="✅ İşlem başarıyla tamamlandı.")
```

- **Throttling (Rate Limit Prevention)**: In bulk channel/role creation operations (such as `f.setup`), `await asyncio.sleep(0.5)` must be added between every Discord API request.

---

### 📌 Stage 7: Test and Verification Protocol

No commit can be made after code completion without running the tests.

1. **Test Package and Syntax**:
   - There is a pytest package under `tests/`: `python -m pytest tests/ -q`. Tests require a live environment (`JWT_SECRET` in `.env`, Oracle wallet under `core/wallet/`); if these are missing, the fixtures fail at setup — this is an environment deficiency, not a code error.
   - After a change, at least the syntax is checked: `python -m py_compile <degisen_dosyalar>`.
2. **Database Integration Test**:
   - It is confirmed that the query works correctly with the Oracle Cloud database.
3. **Web API Test**:
   - It is checked that the API endpoints respond correctly with `uvicorn web.api.main:app`.

---

### 📌 Stage 8: Reporting and Git Standards

> [!IMPORTANT]
> **Reporting Standard**:
> 1. The report file name is created with the latest commit hash: `docs/<commit_hash>-<özellik_adı>_report.md`
> 2. **Date and Time** information must absolutely be at the beginning of the report text.

#### Mandatory Report Template:
```markdown
# 📋 Geliştirme ve Test Raporu — Commit `<commit_hash>`

**Tarih ve Saat:** 2026-09-07 14:15:00 UTC+3  
**Modül / Kapsam:** `Commands/economy.py`, `core/database.py`  
**Geliştirici / Rol:** Antigravity Assistant  
**Durum:** Başarılı / Test Edildi ✅

---

## 🎯 1. Amaç ve Kapsam
Yapılan geliştirmenin veya düzeltilen hatanın özeti.

---

## 🛠️ 2. Yapılan Değişiklikler
- `Commands/...`: Değişiklik detayı.
- `docs/...`: Rapor eklendi.

---

## 🧪 3. Yapılan Testler ve Çıktılar
- **Test 1:** Yerel DB ve syntax kontrolü -> PASSED
- **Test 2:** Embed ve yetkilendirme doğrulaması -> PASSED

---

## ✅ 4. Doğrulama Kontrol Listesi
- [x] Docstring ve Help açıklamaları yazıldı.
- [x] `@kumiho_check` ile yetkilendirildi.
- [x] `EmbedBuilder` ile özel embed tasarlandı.
- [x] Oracle DB sorguları optimize edildi.
- [x] Etkileşimlerde `defer()` kuralı uygulandı.
- [x] Rapor kesin tarih-saat ile dokümante edildi.
```

---

## 📋 3. Developer Checklist

Check off this list on every development:

- [ ] **1. Category & Cog**: Was the command added to the correct file and standard `category`?
- [ ] **2. Docstring**: Were the short summary, Usage and Parameters written?
- [ ] **3. Permission**: Was `@kumiho_check(default_access="...")` added?
- [ ] **4. Embed**: Was a rich embed designed with `EmbedBuilder`?
- [ ] **5. Oracle DB**: Are `FETCH FIRST`, `"LEVEL"` and the `?` placeholder used correctly in queries?
- [ ] **6. UI & Defer**: Was `await interaction.response.defer()` used in Button/SelectMenu handlers?
- [ ] **7. ModPanel**: If it is an admin command, was a button and modal added inside `f.modpanel`?
- [ ] **8. Web Panel**: Were the web dashboard logs and the `CommandManagementPage` matrix checked?
- [ ] **9. Documentation**: Was a page added under `web/docs/docs/` with real code, algorithm and `<DiscordEmbed>`?
- [ ] **10. Test**: Did `python -m pytest tests/` (with environment variables/wallet present) and the `py_compile` check pass?
- [ ] **11. Report**: Was the `docs/<commit_hash>-..._report.md` file created with date-time?
- [ ] **12. Git Safety**: No unauthorized connection was made to the VPS, and `npm run build` was not run on the server.

---

## 🛠️ 4. End-to-End 5-Stage Standard Command Addition Protocol

The following 5 stages must mandatorily be applied for every new command to be added to the Kumiho Bot (especially management/moderation commands):

### 1. Algorithm and Core Coding
- Defined with the `f.` prefix by default. Slash commands are only used in the `Commands/administration/permissions.py` and `Commands/forms.py` pattern (see Stage 1).
- Authorized with `core.checks` (`@kumiho_check("owner")` or `@kumiho_check("public")`; `@kumiho_app_check(...)` for slash). `core/checks.py` only recognizes the `owner`/`public` values — `"admin"` is not a valid value.
- The `can_moderate` hierarchy shield is run.
- In bulk operations, `asyncio.sleep(0.5 - 1.0)` rate limit protection is added.
- The action is atomically logged to Oracle DB with `bot.db.log_admin_event`.

### 2. Rich Embed Design (`EmbedBuilder`)
- `core.embed.EmbedBuilder` is used instead of raw text.
- Color semantics (`EmbedBuilder(color=...)`): `discord.Color.green()` for success, `discord.Color.blurple()` for panel (the EmbedBuilder default), `discord.Color.red()` for error, `discord.Color.orange()` for warning.
- User, authorized user, reason and timestamp fields are filled in.

### 3. Interactive Modpanel Integration (`f.modpanel`)
- Admin commands are added to `ModPanelView` as a `discord.ui.Button` and, when needed, a `Modal`.
- **3-Second Rule:** `await interaction.response.defer(ephemeral=True)` is called on the first line, before any database or API operation.

### 4. Web Dashboard & REST API Integration
- The command is made openable/closable from the web with `web/api/main.py` and `CommandManagementPage.jsx`.
- The new action type (badge/filter) is defined inside `ModLogPage.jsx`.

### 5. Docusaurus Documentation Portal (`web/docs/docs/`)
- A page is opened or updated under `web/docs/docs/<kategori>/<sayfa>.mdx`.
- A real code excerpt, background algorithm, `<DiscordEmbed>` component and GitHub deep link (`https://github.com/mrKyrik/foxy-bot/blob/main/...#L...`) are added.
- A copy-paste runnable Cog template is given for newcomers.
