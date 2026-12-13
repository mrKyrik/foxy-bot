# Bot Core — Developer Guide

**Date + Time:** 2026-12-11 12:12 (Asia/Istanbul)
**Scope:** `main.py`, `core/` (6 files), `Events/` (8 files) — including command
registration/prefix, `EmbedBuilder`, and the logging flow.
**Method:** This document was written without changing code, by reading the files line by line.
Line references (`dosya:satır`) refer to the current state in this worktree; they may
shift as the code changes. `.env` values do not appear in this document.

Full list of the files covered (15 files):

| File | Lines | Role |
|---|---|---|
| `main.py` | 838 | Process entry point, bot instance, help, error pipeline, cog loader |
| `core/__init__.py` | 2 | Empty package marker |
| `core/checks.py` | 122 | Command permission gate (prefix + slash) |
| `core/database.py` | 646 | Oracle async pool + SQLite→Oracle SQL translation |
| `core/embed.py` | 93 | `EmbedBuilder` (fluent embed builder) |
| `core/logger.py` | 79 | Application logging setup |
| `core/utils.py` | 105 | JSON helpers, duration parser |
| `Events/applications.py` | 90 | Application thread accept/reject logs |
| `Events/invites.py` | 121 | Invite cache + invite logs |
| `Events/members.py` | 298 | Member leave/join, role restore, ban/unban |
| `Events/messages.py` | 189 | Message delete/edit/bulk-delete logs |
| `Events/moderation_events.py` | 92 | Audit-log-based moderation logs |
| `Events/offline_forms.py` | 102 | Deferred form publishing (30s loop + presence) |
| `Events/server.py` | 252 | Channel/role/emoji/server event logs |
| `Events/voice.py` | 198 | Voice channel session logs |

---

## 1. Architecture summary

### 1.1 Layers

```
main.py                         süreç, bot örneği, help, hata hattı, cog yükleyici
  ├─ core/checks.py             komut yetki kapısı (decorator'lar framework'e takılır)
  ├─ core/database.py           Database: Oracle havuz, SQL çevirisi, log/cache metotları
  ├─ core/embed.py              EmbedBuilder: discord.Embed için fluent sarmalayıcı
  ├─ core/logger.py             setup_logging(): kök logger → dosya + konsol
  ├─ core/utils.py              json_load/json_save, parse_duration (çekirdek dışı yardımcılar)
Commands/ (bu belgenin kapsamı dışı)  kullanıcı komutları (cog'lar)
Events/                         gateway olay listener cog'ları (komut içermez)
```

### 1.2 Startup sequence (main)

1. `core/logger` is imported and `setup_logging()` is called (`main.py:47,50`).
   Actually the order is almost the reverse: module imports (`main.py:17-27`) and
   `load_dotenv()` (`main.py:35`) run first; the token is read from env
   (`main.py:37-39`, otherwise `RuntimeError` at import time).
2. `intents` are set up (`main.py:56-62`): on top of `discord.Intents.default()`,
   `message_content`, `members`, `guilds`, `presences`, `voice_states`, `invites`.
3. `bot_owner_ids` is parsed from the env `OWNER_ID` (`main.py:474`); the bot instance
   is created with a fixed `command_prefix="f."`, `help_command=MyHelp()`, `owner_ids`
   (`main.py:476-481`).
4. `main()` (`main.py:818-832`): loop exception handler → `bot.db = Database()`
   (`main.py:823`) → `await bot.db.init()` (`main.py:824`) → inside `async with bot:`
   `await load_cogs()` (`main.py:828`) → `await bot.start(TOKEN)`
   (`main.py:829`); in `finally`, `bot.db.close()` (`main.py:831-832`).
   **The DB is ready before the cogs** — cogs assume `bot.db` exists.
5. `setup_hook` (`main.py:446-472`) registers persistent views/dynamic items before
   the bot starts (ticket, private voice, form views; each block in a separate
   try/except). **There is no `bot.tree.sync` call inside `main.py`** — slash
   sync is not done in this file.

### 1.3 Command registration and prefix

- The prefix is a **fixed string** `f.` (`main.py:477`); it is not env or callable.
- There is no `@bot.command` definition at all in `main.py`. All user commands
  live in the cogs loaded via `load_cogs()` (`main.py:487-528`) through
  `bot.load_extension(...)`:
  - `.py` files under `Commands/` that do not start with `_` (`main.py:495-505`),
    but the legacy module in `_SKIP = {"moderation"}` (`main.py:494`) is skipped.
  - The `Commands/administration/` subpackage as well (`main.py:508-519`).
  - `Events/` files (`main.py:521-528`).
  Each load is inside a separate try/except; if one blows up the others still load, and the error
  becomes `log.error("Cog yüklenemedi: ...")`. **Directory listing (`os.listdir`)
  is outside the try** (`main.py:495,510,522`) — if the folder is missing, `main()` crashes.
  Ordering depends on `os.listdir` order (no guarantee); files with a `_` prefix are skipped.
- The only built-in command is help: `MyHelp` (`main.py:247-434`) provides `f.help` and the alias
  `f.h` (`main.py:252-255`).
- Message pipeline: `on_message` (`main.py:769-785`) does the bot-ban SQL check, then
  calls `bot.process_commands(message)` (`main.py:785`). Prefix commands depend on this pipeline
  and the `message_content` intent (`main.py:57`). Slash commands arrive via gateway
  interactions and do not pass through this pipeline.
- Permissions: commands are marked with the `@kumiho_check` / `@kumiho_app_check` decorators
  (see §3.2). The Web API registry reads the `__kumiho_default_access__` attribute
  (`main.py:615`).

### 1.4 Logging flow (summary)

```
modül: logging.getLogger(__name__)          (main.py:51, core/checks.py:10, core/utils.py:18, ...)
  └─ kök logger (seviye DEBUG)              core/logger.py:68-71
       ├─ RotatingFileHandler  Data/discord.log, 5MB × 3, seviye DEBUG   core/logger.py:48-56
       └─ StreamHandler (konsol), seviye INFO                            core/logger.py:61-63
discord / discord.http / discord.gateway logger'ları WARNING'e çekilir  core/logger.py:75-77
```

Separately, the in-Discord "log channel" flow is a *separate* concept: the `Events/` cogs
read a channel + toggle from the `log_settings` / `db_log_settings` tables, post an embed to Discord
and write to the DB via `Database.log_admin_event` / `log_db_event` (§5).

---

## 2. Data flow diagrams (text)

### 2.1 Prefix command flow

```
Kullanıcı mesajı "f.xxx ..."
  → main.on_message (main.py:769)
      → bot ise: return (main.py:770-771)
      → bot_bans SQL kontrolü (main.py:774)  [hata = fail-open, except: pass main.py:782-783]
  → bot.process_commands (main.py:785)
  → cog komutu + @kumiho_check predikatı (core/checks.py:106-109)
      → evaluate_kumiho_permissions (core/checks.py:20-98)
          DM? → sahip listesi kontrolü (checks.py:36-41)
          bot sahibi? → True (checks.py:44-46)
          sunucu sahibi? → True (checks.py:49-50)
          DB: command_permissions satırı (checks.py:55-84)
             is_enabled=0 → CommandDisabled
             allowed_roles ∩ user.roles = ∅ → CommandNotAllowed
             DB hatası / bozuk JSON → fail-closed CommandNotAllowed
          fallback: admin → True; "owner" default → reddet; "public" → True (checks.py:89-98)
  → komut gövdesi (Commands/ altında)
  → hata olursa: _handle_command_error (main.py:671-733, sıralı isinstance zinciri)
      → on_command_error (main.py:735-748) Forbidden'da DM fallback dener
```

The slash counterpart calls the same `evaluate_kumiho_permissions` via `kumiho_app_check`
(`core/checks.py:118-121`), and errors are answered ephemerally via `@bot.tree.error` → `on_app_command_error`
(`main.py:751-765`).

**Important difference:** the prefix path uses the *fully qualified* command name (`qualified_name`,
e.g. group+subcommand) whereas the slash path uses only the leaf name
(`interaction.command.name`, `core/checks.py:107` vs `:119`). For grouped
commands the `command_name` key in the DB may differ between the two paths.

### 2.2 Gateway event → log flow (Events pattern)

```
Discord gateway olayı
  → Events/*.py içindeki @commands.Cog.listener()
  → (a) helper: log_settings / db_log_settings satırından kanal + şalter oku
  → (b) bot.db.log_db_event(...)          → DB katmanı şalteri tekrar denetler
                                             (db_log_settings.<setting_key>), fail-open
        veya bot.db.log_admin_event(...)  → admin_events tablosu (şalter yok, her zaman yazar)
  → (c) log kanalına discord.Embed gönder (cog içi şalter kontrolüyle;
        çoğu yerde yalnızca discord.Forbidden yakalanır)
  → (ç) cache güncelleme (channel_cache / user_cache / roles / saved_roles)
```

*Where* the toggle check happens varies by file (§6.3 risk).

### 2.3 Startup chain

```
python main.py
  → load_dotenv (main.py:35), TOKEN zorunluluğu (main.py:37-39)
  → setup_logging (main.py:50)
  → KumihoBot örneği (main.py:476-481)
  → asyncio.run(main()) (main.py:835-836)
      → loop exception handler (main.py:820)
      → Database().init() → Oracle havuz (min=2,max=20) + channel_cache DDL denemesi
      → setup_hook: kalıcı view kayıtları (main.py:446-472)
      → load_cogs: Commands/ + Commands.administration/ + Events/ (main.py:487-528)
      → bot.start(TOKEN)
  → ilk on_ready: _ready_done guard (main.py:540-543)
      → bg_sync_cache arka plan görevi (main.py:552-566,569)
      → presence (main.py:571-578), sahip DM'leri (main.py:582-591)
      → bot_commands_registry yeniden inşası (main.py:595-622)
```

---

## 3. `core/` — file by file

### 3.1 `core/__init__.py` (2 lines)

- `core/__init__.py:1-2`: only `from __future__ import annotations` and a comment.
  No class/function/`__all__`/re-export. The common API is reachable only via submodule
  paths (such as `core.embed.EmbedBuilder`). No side effects.
- Caller: indirect — imports of `core.checks`, `core.embed`, etc. initialize the package
  (`main.py:47`, `main.py:625`, `main.py:686`).

### 3.2 `core/checks.py` — command permission gate

Module level:

| Item | Location | Note |
|---|---|---|
| `log` | `core/checks.py:10` | `logging.getLogger(__name__)` |
| `CommandDisabled` | `core/checks.py:12-13` | **Dual inheritance:** `app_commands.CheckFailure` + `commands.CheckFailure` — caught in both the slash and prefix error handlers |
| `CommandNotAllowed` | `core/checks.py:15-16` | Same dual inheritance |
| `OWNER_IDS_RAW` | `core/checks.py:18` | `os.getenv("OWNER_ID", "")` — read **at import time** |

#### `evaluate_kumiho_permissions(interaction_or_ctx, cmd_name, default_access) -> bool` — `core/checks.py:20-98`

- **Parameters:** `interaction_or_ctx` (`discord.Interaction` or prefix
  `Context`), `cmd_name: str`, `default_access: str` (`"public"`/`"owner"`).
- **Return:** always `True` **or an exception** (never returns `False`).
- **Flow order:**
  1. Extract `user`/`guild`/`bot` by type (`core/checks.py:26-33`).
  2. **DM** (`core/checks.py:36-41`): if `default_access == "owner"`, a user not in the env owner
     list (`core/checks.py:38`) gets `CommandNotAllowed`.
  3. **Bot owner bypass:** a user in the env list gets `True` (`core/checks.py:44-46`).
     Note: discord.py's `bot.owner_ids` is *not* included in this bypass; only the env list.
  4. **Guild owner bypass:** `guild.owner_id` (`core/checks.py:49-50`).
  5. `is_admin` is computed (`core/checks.py:52`); its use is deferred to step 6.
  6. **DB check** `core/checks.py:55-84`:
     `SELECT is_enabled, allowed_roles FROM command_permissions WHERE guild_id=? AND command_name=?`
     - Row exists and `is_enabled == 0` → `CommandDisabled` (`core/checks.py:62-63`).
     - If `allowed_roles` is filled, JSON parse (`core/checks.py:65-72`); corrupt JSON →
       `log.error` + `CommandNotAllowed` (**fail-closed**).
     - Role list ∩ `user.roles` empty → `CommandNotAllowed` (`core/checks.py:77-78`);
       non-empty intersection → `True` (`core/checks.py:79`).
     - Other DB errors → `core/checks.py:83-84` log + fail-closed.
  7. **Fallback** (`core/checks.py:89-98`): admin → `True`; `default_access=="owner"`
     → `CommandNotAllowed`; otherwise (public) → `True`.
- **Callers:** the two predicates (below); direct import
  `Commands/administration/moderation.py:17`, `tests/test_checks_fail_closed.py:12`.
  Also wait_for/React-less cogs (`Commands/forms.py:15`) use the same decorator family
  (out of scope; this document only notes the decorator usage count).
- **Risks:**
  - The owner list comes only from env; a wrong/missing env owner also locks out.
  - Env is read only at import time (`core/checks.py:18`); a change requires a restart.
    The same variable is *also* read in `main.py:42` — two independent reads.
  - The admin bypass cannot **override** a role requirement: if the role list is filled and the user has no
    role, even an admin is rejected at `core/checks.py:78`.
  - The DB row is read by positional index (`row[0]`, `row[1]` — `core/checks.py:59-60`);
    if the column order changes it is silently misinterpreted.

#### `kumiho_check(default_access="public")` — `core/checks.py:100-110` (prefix)

- Writes the `__kumiho_default_access__` attribute onto the target function
  (`core/checks.py:105`) — this is read in the registry at `main.py:615`.
- The predicate calls `evaluate_kumiho_permissions` with `ctx.command.qualified_name`
  (`core/checks.py:106-108`); returns `commands.check(predicate)(func)` (`core/checks.py:109`).
- discord.py API: `discord.ext.commands.check`.

#### `kumiho_app_check(default_access="public")` — `core/checks.py:112-122` (slash)

- Writes the attribute (`core/checks.py:117`); the predicate uses `interaction.command.name`
  (or `"unknown"` if missing) (`core/checks.py:118-120`);
  returns `app_commands.check(predicate)(func)` (`core/checks.py:121`).
- discord.py API: `discord.app_commands.check`, `discord.Interaction`.

Usage: `@kumiho_check`/`@kumiho_app_check` appear in 142 places in the workspace in total
(`Commands/fun.py` 35, `economy.py` 28, `moderation.py` 23, `leveling.py` 17, etc.).

### 3.3 `core/embed.py` — `EmbedBuilder`

Contract in the module docstring: `core/embed.py:10-18` (build → `.build()` → `ctx.send(embed=...)`).

| Method | Location | Parameters | Return | Behavior |
|---|---|---|---|---|
| `__init__` | `core/embed.py:28-38` | `title=None`, `description=None`, `color=discord.Color.blurple()` | `None` | Creates an internal `discord.Embed`, stores it in `self.embed` |
| `set_author` | `core/embed.py:44-51` | `name`, `icon_url=None`, `url=None` | `self` | Wraps `Embed.set_author` |
| `set_thumbnail` | `core/embed.py:53-55` | `url` | `self` | `set_thumbnail(url=url)` |
| `set_image` | `core/embed.py:57-59` | `url` | `self` | `set_image(url=url)` |
| `set_footer` | `core/embed.py:61-65` | `text`, `icon_url=None` | `self` | `set_footer(text=text, icon_url=icon_url)` |
| `add_field` | `core/embed.py:67-71` | `name`, `value`, `inline=False` | `self` | Wraps `add_field(...)` |
| `set_timestamp` | `core/embed.py:73-81` | `dt=None` | `self` | If absent, `datetime.now(timezone.utc)`; assigns directly to `self.embed.timestamp` |
| `set_color` | `core/embed.py:83-85` | `color` | `self` | `self.embed.color = color` |
| `build` | `core/embed.py:91-93` | — | `discord.Embed` | Returns `self.embed` **itself** (not a copy) |

- **Callers:** `EmbedBuilder(` appears on 70 lines in the workspace:
  `Commands/administration/moderation.py` 57, `Commands/leveling.py` 8,
  `main.py` 4 (`main.py:688,698,708,718`). `Commands/administration/settings.py:6`
  only imports it.
- **Risks:** no length/field validation (if Discord embed limits are exceeded, `discord.HTTPException` at send
  time); because `build()` returns the same object, chaining after build also
  mutates an embed already delivered; `set_timestamp` does not validate a naive
  `datetime`.

### 3.4 `core/logger.py` — `setup_logging()` (`core/logger.py:20-79`)

- **Parameters:** `log_file: str = "Data/discord.log"`, `level: int = logging.INFO`.
  **Return:** `None`.
- **Flow:** the `_CONFIGURED` flag is set to `True` *before* the handlers are installed
  (`core/logger.py:32`); if already `True`, early return (`core/logger.py:30-31`).
  The directory is created (`core/logger.py:35`); formatter `[%(asctime)s] [%(levelname)-8s]
  [%(name)s] %(message)s`, date `%Y-%m-%d %H:%M:%S` (`core/logger.py:40-43`);
  file handler `RotatingFileHandler` UTF-8, 5MB×3, `DEBUG`
  (`core/logger.py:48-56`); console `INFO` (`core/logger.py:61-63`); root logger
  `DEBUG` + two handlers (`core/logger.py:68-71`);
  `discord*` loggers `WARNING` (`core/logger.py:75-77`); final info message
  (`core/logger.py:79`).
- **Caller:** single call `main.py:50`; import `main.py:47`.
- **Risks:** the `level` parameter is **unused** (root/file `DEBUG`, console fixed
  `INFO`); the default path is CWD-relative (`core/logger.py:20`), no `BASE_DIR` logic;
  if a bare filename is given `os.makedirs("")` raises (`core/logger.py:35`);
  because the flag is set early, a setup interrupted midway cannot be retried in the same process.

### 3.5 `core/utils.py` — helpers

Module level: `log` (`core/utils.py:18`). There is **no** `discord` import.

#### `json_load(file) -> dict` — `core/utils.py:24-43`

- The path is converted to `str()`, `{}` if missing (`core/utils.py:34-36`); read as UTF-8; if the JSON root is
  not a dict, `{}`; `JSONDecodeError`/`OSError` → `log.warning` + `{}`
  (`core/utils.py:38-42`).
- **Callers:** `Commands/automod.py:31`, `Commands/giveaways.py:28`,
  `Commands/administration/setup.py:1157,1173,1250,1280,1304`.
- **Risk:** `UnicodeDecodeError` is not caught — a wrongly encoded file raises an exception.

#### `json_save(file, data) -> None` — `core/utils.py:46-60`

- Creates the directory if missing (`core/utils.py:55`); `json.dump(..., indent=4,
  ensure_ascii=False)` (`core/utils.py:57-58`); `OSError` → `log.error`, exception swallowed
  (`core/utils.py:60`). Since there is no return value the caller cannot see the failure.
- **Callers:** `Commands/automod.py:243,339,362`, `Commands/giveaways.py:72,190,217`,
  `Commands/administration/setup.py:1163,1257,1287,1310`.
- **Risk:** the write is not atomic; unserializable data raises `TypeError` (uncaught).

#### `parse_duration(duration_str: str) -> int` — `core/utils.py:71-97`

- Regex `core/utils.py:67`: `(?P<value>\d+)\s*(?P<unit>[smhd]?)`, unit map
  `core/utils.py:68` `{"s":1,"m":60,"h":3600,"d":86400}`. Empty/`None` → `0`
  (`core/utils.py:88-89`); all matches are summed (`core/utils.py:92-95`); a unitless
  value counts as minutes. Examples `core/utils.py:83-86`.
- **Single caller:** `Commands/giveaways.py:155`.
- **Risks:** unmatched characters are silently skipped (`"10w"` → 600s); a negative sign is
  skipped (`"-5m"` → 300); decimals are split (`"1.5h"` → 60 + 18000 = 18060);
  non-`str` input raises `AttributeError`.

#### `CONFIRM_WORDS` — `core/utils.py:105`

- `{"evet","yes","onayla","confirm","kabul"}` mutable global `set`.
  There is no caller in the workspace — effectively dead code. Not case-insensitive.

### 3.6 `core/database.py` — Oracle pool + SQL translation

Dialect contract: callers write **SQLite-looking SQL + `?` binds**; in reality it is
translated to Oracle with regexes. IDs everywhere go to VARCHAR2 columns via `str()`.

Module level: `PROJECT_ROOT` (`core/database.py:44`), `.env` loading
(`:45-46` and again `:196-197` — at import time *and* inside `init()`),
`WALLET_DIR` (`:50`, env `KUMIHO_WALLET_DIR` or `core/wallet/`),
`TABLE_PRIMARY_KEYS` (`:52-74`, 21 tables — used in the MERGE translation).

#### `DBRow` (dict subclass) — `core/database.py:7-40`

| Method | Line | Behavior |
|---|---|---|
| `__init__(cols, vals)` | `:8-11` | Lowercases column names, fills the dict; raw `vals` also stored |
| `__getitem__(key)` | `:13-20` | `int` → `vals[key]` (negative indices allowed); `str` → case-insensitive dict access |
| `get(key, default=None)` | `:22-31` | For `int`, out-of-range/negative → `default` — **asymmetric** with `__getitem__` |
| `__contains__(key)` | `:33-36` | For `str`, checks lowercased |
| `__iter__` | `:38-40` (comment) | No intentional override; iteration is over the keys |

Caller: only the `rowfactory` lambdas inside `fetchone`/`fetchall` (`:374`, `:386`).

#### SQL segment helpers

| Function | Line | Purpose |
|---|---|---|
| `_split_sql_segments(query)` | `:76-121` | Splits the query into code / protected (single-quote literal, double-quote identifier, `--` and `/* */` comments) segments; Oracle `q'[...]'` unsupported (`:85`) |
| `_apply_outside_literals(query, func)` | `:124-129` | Applies the transformation only to unprotected segments |
| `_code_only(query)` | `:132-136` | Joins only the code segments (trigger checks) |
| `_split_top_level_commas(text)` | `:139-159` | Splits on commas at paren depth 0 (MERGE column/value separation) |

#### `Database` class — `core/database.py:162-646`

**Lifecycle:**

| Method | Line | Description |
|---|---|---|
| `__init__()` | `:167-171` | `pool=None`, `_pool_open=False` |
| `user_db` / `admin_db` (property) | `:173-179` | Legacy compatibility stub; always returns `self` (no separate pool) |
| `async init(ensure_schema=True)` | `:181-224` | Idempotent (early return if open, `:188`). Env `DB_USER/DB_PASSWORD/DB_DSN` (`:199-201`); `oracledb.create_pool_async(min=2, max=20, increment=2, config_dir=WALLET_DIR, wallet_location=WALLET_DIR, wallet_password=DB_PASSWORD)` (`:205-215`) — the wallet password is assumed to be the same as the DB password. On error: resets state, logs, **raises** (`:220-224`). On success `_ensure_channel_cache_columns()` |
| `is_pool_open()` | `:226-228` | `pool is not None and _pool_open` (no caller within scope) |
| `async _ensure_channel_cache_columns()` | `:230-240` | `ALTER TABLE channel_cache ADD (deleted_at TIMESTAMP)`; if the error text contains `00955`/`already exists` pass silently, else log (does not raise) |
| `async close()` | `:242-257` | First `pool=None, _pool_open=False`, then `await pool.close()` (DPY-1002 prevention); a close error is swallowed as a warning |

**SQL translation layer `_translate_query(query) -> str`** — `core/database.py:259-355`, sequential, literal-protected:

1. `LIMIT <sayı>` → `FETCH FIRST <sayı> ROWS ONLY` (`:275-278`); `LIMIT ?` → `FETCH FIRST ? ROWS ONLY` (`:279-282`).
2. `INSERT OR REPLACE INTO t (cols) VALUES (vals)` → `MERGE INTO ... USING (SELECT vals AS cols FROM DUAL) s ON (...) WHEN MATCHED THEN UPDATE SET ... WHEN NOT MATCHED THEN INSERT ...` (`:287-309`). If there is no match (no column list, etc.) the query **passes through unchanged**.
3. `INSERT OR IGNORE INTO ...` → `BEGIN INSERT INTO ...; EXCEPTION WHEN DUP_VAL_ON_INDEX THEN NULL; END;` (`:312-313`).
4. `INSERT ... ON CONFLICT (cols) DO UPDATE SET ...` → `MERGE INTO` (`:316-339`); the `excluded.` prefix becomes `s.` (`:331`).
5. `\blevel\b` → `"LEVEL"` (Oracle reserved word; `levels`/`level_rewards` unaffected) (`:344-347`).
6. `?` → sequential bind numbers `:1, :2, ...`; a `?` inside a literal does not consume a counter (`:349-354`). The `?`s produced in MERGE conversions are also numbered at this stage — order is preserved.

**Basic CRUD:**

| Method | Line | Behavior |
|---|---|---|
| `async execute(query, *args)` | `:357-363` | Translation + `pool.acquire()` + `cursor.execute` + **`commit()`**; returns no rowcount/lastrowid |
| `async fetchone(query, *args)` | `:365-376` | Sets `conn.autocommit=False`; `DBRow` from `cursor.description`; leaves it without commit/rollback |
| `async fetchall(query, *args)` | `:378-388` | Same as `fetchone` but does **not** set `autocommit=False` (inconsistency) |
| `async executemany(query, data)` | `:390-396` | Translation + `cursor.executemany` + `commit()` |

None of the three guards against a closed pool — `None.acquire()` → `AttributeError`.

**Specific methods:**

| Method | Line | Table / policy |
|---|---|---|
| `async log_admin_event(guild_id, admin_id, action_type, target_id, reason="Belirtilmedi")` | `:402-421` | `INSERT admin_events(..., timestamp=SYSTIMESTAMP)`; the error **propagates** (not swallowed), `log.info` first |
| `async log_db_event(guild_id, event_type, setting_key, user_id, details, channel_id=None)` | `:423-472` | `db_log_settings` toggle check (early return if `row[setting_key]!=1`); if no row, tries `INSERT OR IGNORE db_log_settings`; a `channel_cache.channel_name` snapshot is embedded in `details`; `INSERT db_event_logs`. Setting/INSERT errors are logged + **swallowed (fail-open)**. `setting_key` is a dynamic column name — not sanitized. If `details` is a dict, `json.dumps(ensure_ascii=False)`, else `str()` |
| `async log_db_events_bulk(events)` | `:474-506` | Each `ev` is a 5-tuple `(guild_id, event_type, user_id, details, channel_id)`; same channel_name snapshot; `executemany`. **No toggle gate**; errors swallowed |
| `async update_user_cache(user_id, username, avatar_url)` | `:508-524` | Raw MERGE (`_translate_query` not used, `:1,:2,:3` binds); error swallowed |
| `async update_channel_cache(guild_id, channel_id, channel_name)` | `:526-542` | Raw MERGE; `deleted_at=NULL` (soft-delete undone on reappearance); error swallowed |
| `async bulk_sync_channel_cache(guild_id, channels)` | `:544-563` | Sequential `update_channel_cache` loop (each a separate connection+commit) + `UPDATE ... SET deleted_at=SYSTIMESTAMP WHERE ... NOT IN (?,...)` for channels not in the list. **Not atomic** |
| `async mark_channel_deleted(channel_id)` | `:565-572` | `UPDATE channel_cache SET deleted_at=SYSTIMESTAMP WHERE channel_id=? AND deleted_at IS NULL`; error swallowed |
| `async update_role_cache(guild_id, role_id, role_name)` | `:574-581` | `INSERT OR IGNORE INTO roles`; error swallowed |
| `async sync_user_roles_bulk(guild_id, data)` | `:583-595` | `DELETE user_current_roles` then `executemany INSERT`; error swallowed; **DELETE and INSERT are separate commits** — if an error occurs in between the table stays empty |
| `async add_user_role(...)` | `:597-604` | `INSERT OR IGNORE user_current_roles`; error swallowed |
| `async remove_user_role(...)` | `:606-613` | `DELETE user_current_roles`; error swallowed |
| `async clear_user_roles(guild_id, user_id)` | `:615-622` | `DELETE user_current_roles`; error swallowed |
| `async fetch_admin_events(guild_id, target_id=None, limit=10)` | `:624-645` | `SELECT * FROM admin_events ... FETCH FIRST {limit} ROWS ONLY`; error propagates. **`limit` is embedded via f-string** — no type check, injection surface |

**In-scope caller summary:** `bot.db` setup `main.py:823-824,832`;
`fetchone` → `main.py:776`, `core/checks.py:56`, all `Events/` files;
`log_db_event` → `Events/voice.py`, `messages.py`, `invites.py`, `applications.py`,
`server.py`, `members.py` (line list in the §5 table); `user_db` →
`main.py:774` (`if bot.db and bot.db.user_db:` — since the stub always returns `self`
the check is effectively meaningless). `sync_user_roles_bulk`, `clear_user_roles`,
`fetch_admin_events`, `is_pool_open`, `admin_db` have no in-scope caller.

**Risks:** the regex translation silently passes unsupported patterns through and they blow up in Oracle
(`LIMIT n OFFSET m`, column-list-less `INSERT OR REPLACE`, `ON CONFLICT DO NOTHING`);
injection surfaces in `fetch_admin_events`'s `limit` and `log_db_event`'s `setting_key`;
no atomicity in sync methods; `bulk_sync_channel_cache`'s `NOT IN` list raises ORA-01795 if it exceeds 999
channels; `fetchone`/`fetchall` autocommit inconsistency; the assumption that the wallet
password equals the DB password; `DBRow` negative-index asymmetry.

---

## 4. `main.py` — file by file

### 4.1 Module level

| Item | Location | Behavior |
|---|---|---|
| Imports | `main.py:17-27` | `asyncio, logging, os, sys, threading, Path`, `discord`, `commands`, `load_dotenv` |
| `BASE_DIR` | `main.py:30` | `Path(__file__).resolve().parent` — cog discovery is based on the repo root, not CWD |
| `load_dotenv()` | `main.py:35` | Loads `.env` |
| `TOKEN` | `main.py:37-39` | `TOKEN` or `DISCORD_TOKEN`; otherwise `RuntimeError` at import time |
| `STATUS` | `main.py:40` | Presence text input (default `f.help`) |
| `MY_TWITCH` | `main.py:41` | Streaming presence URL input |
| `OWNER_IDS_RAW` | `main.py:42` | Owner list; also read independently in `core/checks.py:18` |
| `setup_logging()` + `log` | `main.py:47-51` | Logger setup and module logger |
| `intents` | `main.py:56-62` | §1.2 |

### 4.2 `HelpPagesView(discord.ui.View)` — `main.py:68-244`

| Method | Location | Behavior / parameter / return |
|---|---|---|
| `__init__(help_command, mapping)` | `main.py:69-90` | `timeout=120`; Prev/Page/Next buttons (`main.py:77-85`); callback binding (`main.py:87-88`); calls `build_dropdown()` |
| `build_dropdown()` | `main.py:92-134` | Groups cogs by `category`/`category_emoji` attributes (defaults `"General"`/`"📜"`); `SelectOption` + single-value `Select`; after `clear_items()` adds select+3 buttons; return `None` |
| `update_buttons()` | `main.py:136-146` | Button disabled states by page count + `Page X/Y` label |
| `interaction_check(interaction)` | `main.py:148-155` | Only the help requester; otherwise ephemeral warning + `False`. Called by the framework |
| `help_select_callback(interaction)` | `main.py:157-213` | `defer()` → `interaction.data["values"][0]` category → `help_command.filter_commands(...)` (error swallowed, `main.py:168-169`) → embed chunks of 6 commands (`main.py:185-207`) → `edit_original_response`. Red embed for an empty category (`main.py:176-183`) |
| `prev_page` / `next_page` | `main.py:215-237` | Shifts the index, `defer()` + `edit_original_response`; `HTTPException` swallowed |
| `on_timeout()` | `main.py:239-244` | Deletes `self.message` if present; `HTTPException` swallowed |

- **Caller:** single production call `main.py:327`.
- **Risks:** `current_embeds[self.index]` (`main.py:211-212,222,234`) — buttons are initially
  disabled (`main.py:78,84`) but if they become active before a category is chosen,
  `IndexError`; `interaction.data["values"][0]` (`main.py:161`) is indexed without validation;
  `self.help_command.context.author` (`main.py:149`) may be stale (the view lives 120s).

### 4.3 `MyHelp(commands.DefaultHelpCommand)` — `main.py:247-434`

| Method | Location | Behavior |
|---|---|---|
| `__init__()` | `main.py:250-256` | `command_attrs={"help": ..., "aliases": ["h"]}` |
| `command_callback(ctx, *, command=None)` | `main.py:258-287` | Resolves the argument by cog name (case-insensitive, `main.py:263-267`) or via the `get_command` chain, delegates to `super()` |
| `send_bot_help(mapping)` | `main.py:289-329` | Admin/owner detection (`main.py:292-305`); collects cogs but **at `main.py:313` stores the original `cmd_list`, not the filtered list**; hides the `"Owner"` cog from unauthorized users (`main.py:311-312`); opening embed + `HelpPagesView`, `destination.send(...)` (`main.py:327-329`) |
| `send_cog_help(cog)` | `main.py:331-368` | Permission gate for the Owner cog (`main.py:332-350`); cog embed + command fields |
| `send_group_help(group)` | `main.py:370-407` | Group signature, subcommand list, alias fields; fixed footer `f.help` text (`main.py:404-406`) |
| `send_command_help(command)` | `main.py:409-434` | Command signature + alias fields; `get_destination().send(embed=...)` |

- **Caller:** `main.py:479`; the methods are called by the discord.py help framework.
- **Risks:** the `main.py:313` bug — hidden/filtered commands can leak into the dropdown;
  `main.py:357` `f"**{cog.description}**" or "..."` — if the description is `None` the f-string
  `"**None**"` (truthy) results, the fallback branch never runs; the owner check is repeated in three places
  (`main.py:292-305`, `332-350`, env scans) — risk of inconsistent updates.

### 4.4 `KumihoBot(commands.Bot)` and the bot instance — `main.py:440-481`

| Item | Location | Behavior |
|---|---|---|
| `__init__(*args, **kwargs)` | `main.py:441-444` | `super().__init__` + `self._ready_done = False` |
| `setup_hook()` | `main.py:446-472` | Persistent view registration: ticket views (`main.py:449-452`), private voice (`main.py:458-460`), form view + dynamic items (`main.py:466-469`); each block separate try/except + `log.error` |
| `bot_owner_ids` | `main.py:474` | `int` set from the `OWNER_ID` env (non-`isdigit` entries filtered out) |
| `bot` instance | `main.py:476-481` | `KumihoBot(command_prefix="f.", intents=intents, help_command=MyHelp(), owner_ids=... or None)` |

- **Risk:** entries filtered by `isdigit()` at `main.py:474` are interpreted separately as strings
  on the help path (`main.py:301-303`) — the two owner definitions can diverge.

### 4.5 `load_cogs()` — `main.py:487-528`

Parameters/return: none / `None` (async). Discovery of `Commands/` (`main.py:495-505`),
`Commands/administration/` (`main.py:508-519`), `Events/` (`main.py:522-528`);
separate try/except + log per file. Caller: `main.py:828`.
API: `bot.load_extension`. Risk: the out-of-try `os.listdir` and ordering nondeterminism in §1.3.

### 4.6 Events (`@bot.event`)

#### `on_ready()` — `main.py:534-622` (+ inner `bg_sync_cache`, `main.py:552-566`)

- Guard: `main.py:540-543` early return if `_ready_done`; the flag is set before the await.
- `bg_sync_cache`: `update_role_cache` / `bulk_sync_channel_cache` / `update_user_cache` for all guilds/roles/channels/members; background task via `main.py:569`.
- Presence: `main.py:571-578` streaming activity (`STATUS`, server count, Twitch URL).
- Owner DMs: `main.py:582-591`, errors `log.warning`.
- Web API registry: `main.py:595-622` — the `bot_commands_registry` table is created,
  `ALTER TABLE` for an old column (error swallowed, `main.py:604-607`), the table is **emptied**
  (`main.py:609`), every non-hidden command via `bot.walk_commands()` is inserted row by row
  (`main.py:611-619`); `default_access` from `__kumiho_default_access__` in the callback
  (`main.py:615`).
- **Risk:** the table is emptied and refilled one by one — if it crashes midway the registry
  stays empty/incomplete. Cache sync makes sequential DB calls (slow on large guilds).

#### Guild/channel events

| Function | Location | Behavior |
|---|---|---|
| `on_guild_join(guild)` | `main.py:628-634` | Log + `bulk_sync_channel_cache` |
| `on_guild_channel_create(channel)` | `main.py:637-640` | `update_channel_cache` |
| `on_guild_channel_delete(channel)` | `main.py:643-659` | Soft-delete in `channel_cache` (`deleted_at=SYSTIMESTAMP`, only if `deleted_at IS NULL`); error warning log |
| `on_guild_channel_update(before, after)` | `main.py:662-666` | Cache update if the name changed |

#### Error pipeline

- `_handle_command_error(ctx, error)` — `main.py:671-733`: sequential `isinstance`
  chain. `CommandNotFound` → plain text; `NotOwner` → `str(error)`;
  `MissingRequiredArgument` → parameter name; `BadArgument` → `f.help`
  redirection; `BotMissingPermissions` → red `EmbedBuilder` (local import
  `main.py:686`); `CommandDisabled` (`main.py:695`) / `CommandNotAllowed`
  (`main.py:705`) → EmbedBuilder; `MemberNotFound` (`main.py:715`);
  `MissingPermissions` → plain text; generic `CheckFailure` → only `log.warning`,
  no reply to the user (`main.py:729-731`); anything unmatched
  `log.error(..., exc_info=error)` (`main.py:733`), user gets no reply.
  **Order is critical:** `CommandDisabled/NotAllowed` must be caught before their parent `CheckFailure`.
- `on_command_error(ctx, error)` — `main.py:735-748`: calls `_handle_command_error`;
  DM fallback on `discord.Forbidden` (error swallowed). Risk: in a DM context
  `ctx.guild.name` may be `None` → `AttributeError` falls into the inner except, silently given up on.
- `on_app_command_error(interaction, error)` — `main.py:751-765` (`@bot.tree.error`):
  ephemeral reply for `CommandDisabled`/`CommandNotAllowed`/`app_commands.CheckFailure`
  (with a `response.is_done()` check); others `log.error`.

#### `on_message(message)` — `main.py:768-785`

Bot authors are ignored (`main.py:770-771`). The `bot_bans` SQL check runs on every message
(`main.py:774-783`); if a row exists it returns without processing the command (silent ban); a query error
is **fail-open** (`except: pass`). Finally `bot.process_commands(message)` (`main.py:785`).
Risk: every message is a DB round-trip; if the `bot.db` attribute is missing, `AttributeError`
(the guard queries the attribute's value, not its existence).

### 4.7 Anti-crash layer — `main.py:791-820`

| Function | Location | Behavior |
|---|---|---|
| `handle_crash(loop, context)` | `main.py:791-795` | Loop exception handler; `log.critical("ANTICRASH (ASYNCIO)...")` |
| `handle_sys_crash(exctype, value, tb)` | `main.py:798-800` | `log.critical("ANTICRASH (SYSTEM)", exc_info=...)` |
| `handle_thread_crash(args)` | `main.py:803-808` | Critical log with `args.exc_type/exc_value/exc_traceback` |
| Assignments | `main.py:811-812` | `sys.excepthook`, `threading.excepthook` — **import-time side effect**; loop handler at `main.py:820` inside `main()` |

### 4.8 Entry point — `main.py:818-836`

`main()`: loop handler (`main.py:820`) → `bot.db = Database()` (`main.py:823`) →
`await bot.db.init()` (`main.py:824`) → inside `async with bot:` `load_cogs()`
(`main.py:828`) + `bot.start(TOKEN)` (`main.py:829`); in `finally` `bot.db.close()`
(`main.py:831-832`). `if __name__ == "__main__": asyncio.run(main())` (`main.py:835-836`).

---

## 5. `Events/` — file by file

Common pattern: each file contains one `commands.Cog` + a module-level `async def setup(bot)` →
`await bot.add_cog(...)`. Listeners are registered with `@commands.Cog.listener()`;
none of them is a command. Returns are `None` unless otherwise stated.
DB logs are usually sent via `bot.db.log_db_event(guild_id, event_type, setting_key,
user_id, details, channel_id=...)`; the toggle check is done partly inside the cog,
partly in the DB layer (inconsistent, §6.3).

### 5.1 `Events/applications.py` — `ApplicationEvents` (`:8`)

| Function | Registration / trigger | Parameter → return | Side effects | Risks |
|---|---|---|---|---|
| `__init__(bot)` | Cog setup (`:11`) | `bot` → — | `self.bot` | — |
| `get_log_channel(guild)` (`:14`) | Helper | `Guild` → `TextChannel\|None` | Reads `log_settings.basvuru_channel`; if unresolvable, `log.warning` | `fetch_channel` errors broadly caught, silent `None` |
| `on_thread_update(before, after)` (`:22-23`) | `@Cog.listener()` | `Thread, Thread` → `None` | Tag "kabul/onay" → `log_db_event(app_accept/app_accept_on)` + green embed; "red/iptal" → `app_reject/app_reject_on` + red embed | Substring matching false positives; multiple tags → multiple logs/embeds; `owner_id` written to the `username` field instead of a name (`:49,73`), avatar `None`; only `Forbidden` caught, a DB error drops the listener |

`setup` (`:89`): `bot.add_cog(ApplicationEvents(bot))`.

### 5.2 `Events/invites.py` — `InviteEvents` (`:8`)

State: a `self.invites: {guild_id: {code: uses}}` cache (`:13`).

| Function | Registration / trigger | Parameter → return | Side effects | Risks |
|---|---|---|---|---|
| `get_log_channel(guild)` (`:15`) | Helper | `Guild` → `TextChannel\|None` | Reads `davet_channel` | — |
| `update_invites_cache(guild)` (`:23`) | Helper | `Guild` → `None` | Refreshes the cache via `guild.invites()` | Only `Forbidden` caught; `HTTPException` drops the listener |
| `on_ready()` (`:30-31`) | Listener | — → `None` | Fills the cache in all guilds | Re-runs on every reconnect |
| `on_guild_join(guild)` (`:35-36`) | Listener | `Guild` → `None` | Fills the cache | — |
| `on_invite_create(invite)` (`:39-40`) | Listener | `Invite` → `None` | Refreshes cache; `log_db_event(invite_create/invite_create_on, ...)` (`:44`) | **7 positional arguments passed** (the trailing `invite.inviter`); the `log_db_event` signature accepts 6 parameters (`core/database.py:423-430`) → `TypeError` at call time |
| `on_invite_delete(invite)` (`:46-47`) | Listener | `Invite` → `None` | Refreshes cache; **again logs the `invite_create` event** (`:51`) | **Bug:** the deletion is logged as "Davet Oluşturuldu"; same 7-argument mismatch |
| `on_member_join(member)` (`:53-54`) | Listener | `Member` → `None` | Old/new invite `uses` comparison; `invite_use/invite_use_on` DB log; embed to `davet_channel` (inviter/code/uses) | On simultaneous joins `break` at the first match (`:70`) → wrong invite attribution; on `Forbidden` the cache is overwritten with an empty list (`:73`); if not found, a DB log is still sent |

`setup` (`:120`).

### 5.3 `Events/members.py` — `Members` (`:17`)

| Function | Location | Behavior | Risks |
|---|---|---|---|
| `__init__(bot)` | `:20` | `self.bot` | — |
| `get_log_channel(guild)` | `:23` | Reads `rol_channel` → `TextChannel\|None` | Error handling is narrower than in the other files (`:30`) |
| `get_mod_settings(guild)` | `:33` | Reads `(mod_channel, mod_role_on)` → `(TextChannel\|None, dict\|None)` | If there is no `mod_channel`, settings are `(None, None)` regardless (`:37`) |
| `on_member_remove(member)` | `:44-45` | Manual kick detection from the audit log → `log_admin_event(KICK)` (if the bot did not do it); DELETE+INSERT of unmanaged roles into `saved_roles`; embed to `rol_channel` | Audit race condition (limit=5, `break` at first match); DELETE/INSERT not atomic; early return if no roles |
| `on_member_join(member)` | `:102-103` | Reads `saved_roles`, restores via `member.add_roles(...)`, deletes the records; embed | Records are deleted even if the restore partially fails (`:131`); only `HTTPException` caught; no hierarchy/permission pre-check |
| `on_member_update(before, after)` | `:147-148` | Per role diff: `log_db_event(role_add/role_remove)`, if not the bot `log_admin_event(ROLE_ADD/ROLE_REMOVE)`, `add_user_role/remove_user_role`, embed to `mod_channel` (toggle `mod_role_on`) | Early return if the role count is the same (`:149`) → same-count changes (swaps) are missed; moderator guess from audit is race-prone |
| `on_member_ban(guild, user)` | `:260-261` | Manual ban from audit → `log_admin_event(BAN)` | Overlap with `moderation_events.py` → double-record risk |
| `on_member_unban(guild, user)` | `:278-279` | Manual unban from audit → `log_admin_event(UNBAN)` | Same double-record risk |

`setup` (`:297`). Note: `import json` (`:8`) is unused. `invites.py` also listens to the same event
(`on_member_join`) — the two cogs run independently, order undefined.

### 5.4 `Events/messages.py` — `Messages` (`:8`)

State: audit cache `{}` + per-guild timestamp (`:13-14`).

| Function | Location | Behavior | Risks |
|---|---|---|---|
| `get_log_settings(guild)` | `:16` | Reads `msg_channel, msg_delete_on, msg_edit_on, mod_channel, mod_msg_on` → `dict\|None` | — |
| `get_log_channel(guild, channel_id)` | `:24` | `int` → `TextChannel\|None` | — |
| `on_message_delete(message)` | `:30-31` | Guesses the deleting moderator via the audit cache (2s TTL, per guild); in every case `log_db_event(msg_delete` or, if a moderator exists, `mod_msg_delete`, `setting_key=msg_delete_on)`; embed: if a moderator deleted it `mod_channel/mod_msg_on`, if the user themselves `msg_channel/msg_delete_on` | Empty-content (attachment-only) messages are skipped (`:36`); if `entry.extra.channel` is `None` the loop aborts with an exception (`:56`); full message content is written to the DB (privacy); cache is cleaned only per guild |
| `on_message_edit(before, after)` | `:114-115` | `log_db_event(msg_edit/msg_edit_on)` (old+new content, jump_url); embed to `msg_channel` | Skipped if the content is the same; attachment-only edits are not caught |
| `on_bulk_message_delete(messages)` | `:165-166` | Only a Discord embed (count+channel); **no DB log** | Includes bot messages; `messages[0]` assumption |

`setup` (`:188`).

### 5.5 `Events/moderation_events.py` — `ModerationEvents` (`:8`)

| Function | Location | Behavior | Risks |
|---|---|---|---|
| `get_mod_log_channel(guild)` | `:14` | Reads `mod_channel` → `TextChannel\|None` | — |
| `on_audit_log_entry_create(entry)` | `:25-26` | Skips the bot's own actions (`:28`); for kick/ban/unban/member_update (timeout)/member_role_update `log_admin_event(mod_kick/mod_ban/mod_unban/mod_timeout/mod_role)` + orange embed to `mod_channel` | The `member_update` filter only checks for the presence of the `communication_disabled_until` attribute (`:44`) → non-timeout updates may also be logged as `mod_timeout`; no toggle check, DB log always; **duplicate records** with the `members.py` logs |

`setup` (`:91`).

### 5.6 `Events/offline_forms.py` — `OfflineForms` (`:10`)

Unlike the others: in addition to a listener it uses `tasks.loop`; no type annotations.

| Function | Location | Behavior | Risks |
|---|---|---|---|
| `__init__(bot)` | `:11` | `random_publish_loop.start()` | The loop starts while the cog is loading |
| `cog_unload()` | `:15` | Synchronous unload hook; `random_publish_loop.cancel()` | In discord.py 2.x unload may be synchronous |
| `random_publish_loop` | `:18-19`, `@tasks.loop(seconds=30.0)`, body `:18-32` | Publishes rows in `pending_offline_forms` with `publish_mode='random' AND publish_at <= now` via `_publish_form`; errors `log.error` | A DB query every 30s; `publish_at` type-compatibility assumption |
| `before_random_publish_loop` | `:33-34`, `@loop.before_loop` | Waits for `bot.wait_until_ready()` | — |
| `on_presence_update(before, after)` | `:37-38` | When a user goes `offline`, publishes rows with `publish_mode='offline' AND submitter_id=?`; errors `log.error` (`:53`) | Presence updates fire frequently; sequential publishing |
| `_publish_form(row)` | `:55` | Deletes the row if there is no guild/channel; `Embed.from_dict` from `embed_json`; extracts the ID from the footer via a `Form ID: (\S+)` regex; **race fix: DELETE first, then `channel.send`**; if an ID exists adds a View with a `trigger_btn_{id}` button; success `log.info`, error `log.error` | Because deletion happens before sending, if sending fails the form is lost (deliberate trade-off, `:82`) |

`setup` (`:101`).

### 5.7 `Events/server.py` — `ServerEvents` (`:8`)

| Function | Location | Behavior | Risks |
|---|---|---|---|
| `get_log_settings(guild)` | `:14` | Returns `(mod_channel, sunucu_channel, dict\|None)`; reads `mod_channel, sunucu_channel` + 5 toggles; `log.warning` if the channel cannot be resolved | Returns `settings=None` if there is no row (`:20`) |
| `_get_audit_user(guild, action, target_id)` | `:39` | Moderator mention from the audit log, else `"Bilinmiyor"` → `str` | Race condition, limit=5 |
| `on_guild_channel_create(channel)` | `:50-51` | Dual toggle: `db_log_settings.mod_channel_on` (DB log) + `log_settings.mod_channel_on` (embed); embed to `mod_channel` | `settings.get` (`:55`) — if there is no row, `None.get` → `AttributeError` risk |
| `on_guild_channel_delete(channel)` | `:74-75` | First `mark_channel_deleted` (soft-delete, name history preserved); then the same log flow as create | Same `settings=None` risk (`:84`) |
| `on_guild_channel_update(before, after)` | `:103-104` | Name changed → `mod_channel` log+embed; permissions changed → `srv_perm/srv_perm_on` log + embed to `sunucu_channel` | The DB log is called without a toggle check (relies on the DB layer); the `settings.get(...)` default is `1` → if the toggle column is missing it counts as "on" |
| `on_guild_role_create(role)` | `:146-147` | `update_role_cache`; `srv_role/srv_role_on` DB log; embed to `sunucu_channel` | `settings=None` risk |
| `on_guild_role_delete(role)` | `:164-165` | `srv_role` DB log + embed | **No deletion** from the role cache (only create updates it) |
| `on_guild_update(before, after)` | `:181-182` | Separate `srv_update/srv_update_on` logs + embeds for name/icon changes | Only name and icon are tracked |
| `on_guild_emojis_update(guild, before, after)` | `:210-211` | `srv_emoji/srv_emoji_on` log + embed for every added/deleted emoji | The moderator is taken only from the audit record of the **first** emoji and applied to all (`:218,232`) |
| `_send_log(channel, embed)` | `:245` | `channel.send`; `log.warning` on `Forbidden` | Only `Forbidden` caught |

`setup` (`:251`).

### 5.8 `Events/voice.py` — `VoiceEvents` (`:9`)

State: `self.sessions: {member_id: join_timestamp}` (`:14`).

| Function | Location | Behavior | Risks |
|---|---|---|---|
| `on_ready()` | `:16-17`, body `:16-55` | Once, guarded by the `voice_synced` flag: if the toggle (`db_log_settings.ses_join_on`) is on, fills `sessions` for non-bot members in voice, `update_user_cache/update_channel_cache`, bulk `log_db_events_bulk(ses_join)` | The flag only protects within the instance lifetime; a restart needs a resync |
| `get_log_settings(guild)` | `:57` | `(TextChannel\|None, dict\|None)`; reads `ses_channel, ses_join_on, ses_switch_on, ses_stream_on` | **`ses_camera_on` is not selected** (`:58`) |
| `on_voice_state_update(member, before, after)` | `:68-69` | Bot members skipped; first `update_user_cache` (`:73`); join → `ses_join` (+channel cache); leave → duration computed via `sessions.pop`, `ses_leave` (setting_key still `ses_join_on`); switch → `ses_switch_leave`+`ses_switch_join` DB, embed `ses_switch_on`; stream on/off → `ses_stream_on/off`; camera on/off → `ses_camera_on/off` | **The session key is only `member_id`** (`:14,34,83,105`) → the same user's sessions in multiple guilds collide; on switch the `sessions` start is not updated → duration includes the previous channel too; the camera embed is conditional via `settings.get("ses_camera_on")` (`:190`) but since the column is not selected it never actually goes out; the same `embed` object is reused for stream+camera; using `ses_join_on` as the setting_key for `ses_leave`/`ses_switch_*` means a DB record independent of the switch toggle |

`setup` (`:197`).

**Loading note:** Events cogs are *not* loaded in `setup_hook` but inside `load_cogs()` by
scanning the `Events/` directory (`main.py:521-528`). Adding/removing a file is
reflected automatically; files with a `_` prefix are skipped; there is no fixed extension list.
The `on_ready` listeners (`invites.py`, `voice.py`) run alongside the central `main.py:535`
handler, both carrying their own guards.

---

## 6. Common changes — step-by-step guide

### 6.1 Adding a new Events listener

1. Open a `.py` file under `Events/` that does **not** start with `_` (e.g. `yeni_olay.py`).
   If it starts with `_`, `load_cogs` skips it (`main.py:523`).
2. Copy the `commands.Cog` class + `@commands.Cog.listener()` for each listener +
   the `async def setup(bot): await bot.add_cog(...)` pattern at the end
   (§5 pattern). The return is assumed to be `None`; do not raise errors, drop silently.
3. If a log channel/toggle is needed, read the `log_settings` / `db_log_settings` row
   via `fetchone("SELECT ... WHERE guild_id=?", str(guild.id))`; bind IDs
   via `str()` (VARCHAR2 compatibility, §3.6).
4. For a DB log call `bot.db.log_db_event(guild_id, event_type, setting_key, user_id,
   details, channel_id=...)` — **mind the argument count** (signature
   `core/database.py:423-430`; the 7-argument bug at `Events/invites.py:44,51`
   raises `TypeError` for this reason). If `details` is a dict it is converted to JSON.
5. For a Discord embed, catch `fetch_channel` errors during channel resolution with `log.warning`;
   catch at least `discord.Forbidden` on sending.
6. Restart — it loads automatically via directory scanning, no registration step.

### 6.2 Changing a new command's default access

1. Use `@kumiho_check("public"|"owner")` (prefix) or
   `@kumiho_app_check(...)` (slash) in the command body (`core/checks.py:100-122`).
   If you put both on the same command the attribute (`__kumiho_default_access__`)
   is overwritten — the last decorator wins.
2. The prefix name uses `qualified_name`, the slash name the leaf name (§2.1 difference).
   Write the `command_permissions.command_name` key in the DB accordingly.
3. To restrict per-guild, add a `command_permissions` row:
   `is_enabled=0` → off; `allowed_roles` JSON list → role enforcement
   (even an admin is rejected if they lack the role, `core/checks.py:77-78`).
4. The owner bypass comes only from the env `OWNER_ID` list
   (`core/checks.py:18,44`) — changing it requires a restart; do not write env values into this document.

### 6.3 Adding a new log event (DB + Discord)

1. Decide whether you need a `<olay>_on` toggle column in `db_log_settings` and a channel column in `log_settings`.
   `log_db_event` checks the toggle in the DB layer via `setting_key`
   (around `core/database.py:438`) and is *fail-open*: if the setting cannot be read,
   the log is still written. If you also want to check the toggle inside the cog, follow the
   dual-toggle pattern on the `server.py` channel create/delete path (`Events/server.py:50-72`).
2. In the `log_db_event` call a `channel_name` snapshot is automatically embedded in `details`
   (around `core/database.py:453`); do not add it manually.
3. To preserve channel name history do **not** delete `channel_cache` rows:
   use the soft-delete (`deleted_at`) pattern (`main.py:643-659`,
   `core/database.py:565-572`). Hard-delete breaks historical log names.
4. For a moderation action use `log_admin_event` (no toggle, always writes;
   error propagates — must be caught by the caller, `core/database.py:402-421`).

### 6.4 Sending a new embed

1. `from core.embed import EmbedBuilder` (`core/embed.py:25`).
2. Chain: `EmbedBuilder(title=..., color=discord.Color.red()).add_field(...).build()`
   — fluent methods return `self` (`core/embed.py:44-85`), `build()` returns the same
   object (`:91-93`): do not chain after build.
3. Check length limits yourself; `EmbedBuilder` performs no validation (§3.3).
4. Color pattern for error embeds: red (`main.py:686-718`).

### 6.5 Adding a new table/column

1. Write the SQL in SQLite dialect (`?` binds, `LIMIT n`, `INSERT OR REPLACE`, etc.);
   the translation layer converts it to Oracle (`core/database.py:259-355`). Do not use
   unsupported patterns (§3.6 risks).
2. If you use `INSERT OR REPLACE`, write the column list explicitly and add the table to
   `TABLE_PRIMARY_KEYS` (`core/database.py:52-74`) — the MERGE conversion needs the PK.
3. For adding a column, follow the idempotent DDL pattern: try `ALTER TABLE ... ADD` at startup,
   pass if `00955/already exists` (`core/database.py:230-240`).
4. For timestamps use `SYSTIMESTAMP` in SQL (DB-side clock).
5. Always bind ID columns via `str()`.

### 6.6 Adding a new cog (Commands side, for information)

Put a file under `Commands/` that does not start with `_` → it loads automatically
(`main.py:495-505`). The name `Commands/moderation.py` is in the `_SKIP` list (`main.py:494`)
— a file with this name is not loaded. If you put it under Administration, the subpackage loop
loads it separately (`main.py:508-519`).

---

## 7. Known risks (verified)

| # | Risk | Location | Impact |
|---|---|---|---|
| 1 | Argument mismatch in invite log calls (7 arguments vs the 6-parameter signature) + the delete event logged as "oluşturuldu" | `Events/invites.py:44,51`; signature `core/database.py:423-430` | `on_invite_create`/`on_invite_delete` raise `TypeError` at call time; invite logs never reach the DB |
| 2 | Duplicate moderation records: `members.py` (kick/ban/unban/role) and `moderation_events.py` log the same manual action twice | `Events/members.py:260,278`; `Events/moderation_events.py:25` | Double `admin_events` records |
| 3 | Audit race condition: the moderator is guessed from the last 5 audit entries + first match | `Events/members.py`, `messages.py`, `server.py:39`, `moderation_events.py` | Wrong/missing attribution under concurrent actions |
| 4 | In `server.py`, if `settings=None` then `settings.get(...)` raises `AttributeError` | `Events/server.py:20,55,84,154` | The listener drops in a guild with no log row |
| 5 | Toggle layer inconsistency: some paths send the DB log unconditionally and leave the toggle to the DB layer, others check inside the cog | `Events/server.py`, `moderation_events.py` vs `invites.py` | A DB record may be created even with the toggle off (fail-open, `core/database.py:423-472`) |
| 6 | Silently swallowed errors: widespread `except discord.Forbidden: pass` on embed sends; `HTTPException` uncaught in most places | All of `Events/` | The listener drops silently; the error is only in the log |
| 7 | Voice session key is only `member_id` → multi-guild collision; the camera toggle is never selected | `Events/voice.py:14,34,58,83,105,190` | Wrong duration computation; the camera embed never goes out |
| 8 | Registry rebuild is not atomic: the table is emptied, then refilled row by row | `main.py:595-622` | If it crashes midway the Web API registry is empty/incomplete |
| 9 | The help dropdown uses the original list, not the filtered list | `main.py:313` | Hidden commands may leak into the dropdown |
| 10 | If `cog.description=None`, `"**None**"` appears in help | `main.py:357` | Cosmetic bug; the fallback does not run |
| 11 | The SQL translation layer silently passes unsupported patterns through | `core/database.py:259-355` | An Oracle error blows up at runtime |
| 12 | Injection surfaces: `fetch_admin_events` `limit` (f-string), `log_db_event` `setting_key` (dynamic column) | `core/database.py:633,642,438` | SQL injection if caller input is dirty |
| 13 | No atomicity in sync methods (DELETE+INSERT are separate commits) | `core/database.py:544-563,583-595` | Half-synced tables are left inconsistent |
| 14 | `main.on_message` does a DB round-trip on every message; the `bot.db` guard is meaningless (stub) | `main.py:774`; `core/database.py:173-179` | Performance; the sense of protection is misleading |
| 15 | Without a token the module cannot be imported; `sys/threading.excepthook` are assigned at import time | `main.py:37-39,811-812` | Test/import side effects |
| 16 | `os.listdir` is outside the try in `load_cogs`; load order is undefined | `main.py:495,510,522` | Startup crashes if a folder is missing; cog order depends on the OS |
| 17 | The `level` parameter in `setup_logging` is unused; the path is CWD-relative | `core/logger.py:20,56,63,69` | Wrong expectations; the log location changes with a different CWD |
| 18 | Message content is written in full to the DB (delete/edit logs) | `Events/messages.py:30,114` | A privacy assessment is needed |
| 19 | Session/role restore records are deleted even if the restore partially fails | `Events/members.py:102-131` | Permanent role loss |
| 20 | `parse_duration` silently mis-parses (unitless means minutes, decimals are split) | `core/utils.py:71-97` | Giveaway duration errors |

---

## 8. Walkthrough — journey of a message

1. The user types `f.yardim` (or any prefix command).
2. `on_message` (`main.py:769`): if not a bot, the `bot_bans` check (`main.py:774`);
   if banned, returns silently and the command is not processed. On a DB error, fail-open:
   the command is still processed (`main.py:782-783`).
3. `bot.process_commands` (`main.py:785`) finds the cog command; if the command is marked with
   `@kumiho_check`, the predicate (`core/checks.py:106-108`) runs:
   DM/owner/admin bypasses, then the `command_permissions` DB check
   (`core/checks.py:55-84`). If rejected, `CommandDisabled`/`CommandNotAllowed`
   are raised.
4. The command body runs; if it raises, `_handle_command_error`
   (`main.py:671-733`) returns an embed/text to the user via its sequential chain or
   only logs it (in particular generic `CheckFailure` and unmatched errors
   go unanswered to the user, `main.py:729-733`).
5. Meanwhile the gateway also triggers the `Events/` listeners: if a message is
   deleted, `messages.py` guesses the deleter from the audit cache, writes a `log_db_event` to the DB
   and posts an embed to the log channel; if a role changes, `members.py`
   updates both `admin_events` and `db_event_logs` and the current-roles table.
6. All process logs go through the root logger to the file (`Data/discord.log`, DEBUG)
   and the console (INFO) (`core/logger.py:48-71`); the anti-crash hooks
   (`main.py:791-812`) mark uncaught errors with `log.critical`.
