# I18N-1 — Architecture Design Research: Core + DB + Locale Chain

> **Type:** Research / design document (doc-only). No product code was changed in this card.
> **Design capital (for all I18N cards):** All command names (prefix + slash) **stay English**; descriptions and bot replies will be in the user's language.
> **Language chain:** user preference (chosen with `/language`) > guild default (chosen by admin) > English (EN fallback).
> **Evidence method:** Every current-state claim was verified in this tree (branch `kumiho/t_db760580-…`, base `ec321a4`) by grep/reading, cited as `file:line`. Line numbers are relative to this base.

---

## 1. Summary — Recommended Decisions

| # | Decision | Recommendation | Rationale (short) |
|---|-------|-------|----------------|
| K1 | Core module | New `core/i18n.py`: pure (DB-free) translation + resolution layer | Testability; cogs bind to this contract, not to the DB (§3) |
| K2 | Lang format | **JSON** (`locales/en.json`, `locales/tr.json`), not gettext | No `msgfmt` compile step, plural is trivial in TR, easy diff/review (§4) |
| K3 | Storing the user language | New table `user_preferences(user_id PK, locale, locale_source, …)` | `user_cache` is a cache table; a preference is persistent data and must not depend on cache sync (§5.1) |
| K4 | Guild default | New table `guild_preferences(guild_id PK, default_locale, …)` | There is no generic `guild_settings` table in the repo; each subsystem uses its own `*_settings` table (§5.2) |
| K5 | Query cost | In-memory TTL cache; DB query only on cache-miss and only at command time | The prefix flow already runs an Oracle query on every message; a second query is unacceptable (§5.4) |
| K6 | Slash auto-save | `interaction.locale` is saved on the first slash as `locale_source='auto'`; never overwrites an `explicit` record | DESIGN CAPITAL: "can be taken automatically and saved" + protecting the user's choice (§6) |
| K7 | Slash descriptions | discord.py built-in `Translator` bridge (`tree.translator` + `locale_str`) | Discord descriptions are a static sync payload; they cannot change per user at runtime — Discord's own localization mechanism is required (§7.3) |
| K8 | Injection order | 1) core+DB+`/language` 2) error layer + embed core 3) cog string migration | Infrastructure first, then bulk text migration (§8) |

---

## 2. Current State (evidence-backed)

### 2.1 There is no i18n infrastructure at all

- There is no `core/i18n.py`. A search for `i18n|locale|gettext` in `core/`, `main.py`, `Commands/administration/*.py` returns **0 results**. The word `language` appears only in unrelated contexts.
- Reply texts are hardcoded Turkish string literals everywhere: **~1856 lines** containing Turkish characters (çğıöşü…) in `Commands/`, `core/`, `main.py` (rough grep measurement; a per-string inventory is the work of the I18N-2+ cards).

### 2.2 Hardcoded texts in the error/help layer

| Point | Location | Status |
|-------|-------|-------|
| Prefix error handler | `main.py:745` `_handle_command_error` (~10 branches) | All hardcoded TR: `"❌ Komut bulunamadı!"`, `f"❌ Eksik argüman: …"`, embed titles `"❌ Bot Yetkisi Eksik"`, `"⛔ Komut Devre Dışı"`, `"❌ Üye Bulunamadı"`, etc. |
| Slash error handler | `main.py:826` `on_app_command_error` | `"❌ Bu komutu kullanmak için yetkiniz yok."`, general error message hardcoded TR |
| Permission-denial texts | `core/checks.py` (`CommandDisabled`, `CommandNotAllowed`) | `raise …("Bu komut bu sunucuda tamamen devre dışı…")` — the text is fixed at raise time; it cannot be re-translated in the handler, the key must be produced at the raise point (§8) |
| `/help` panel | `main.py:249` `MyHelp` (+ `HelpPagesView:70`) | **Mixed language:** titles/descriptions in English (`"Interactive Help Center"`, `"No description."`), cog descriptions in Turkish (from cog docstrings) |
| Usage embed | `core/embed.py:186` `usage_embed` | `"ℹ️ Kullanım"`, `"Komut şu şekilde kullanılır:"` hardcoded TR; `fields=[("Komut", …)]` |
| DM fallback error message | `main.py:810` `on_command_error` (`Forbidden` branch) | A long hardcoded TR sentence |

### 2.3 Embed and reply contract

- `core/embed.py:114` `standard_embed(...)` + `:150 success_embed`, `:169 error_embed`, `:186 usage_embed` — the visual standard lives here. Texts arrive as parameters; the only language-sensitive point in the core is the `usage_embed` title/body.
- `core/embeds.py:25` `_build(...)` — color/footer/timestamp standard. Footer: `f"Kumiho • /{command}"` (`:56`). Since the command name already stays EN, the footer needs no change; title/description arrive translated from the caller.
- `core/responses.py:19` `respond(ctx, *, embed/content/view/ephemeral)` — single prefix/slash contract. **No locale parameter**; the I18N layer will sit not here but on top of the call (where the text is produced) (§8).
- `main.py:489` bot: `command_prefix="f."`, hybrid commands are widespread (`Commands/economy.py` etc. `@commands.hybrid_command(name="daily", description="Günlük ödülünüzü alır.")`).

### 2.4 Oracle schema facts (constraints on the design)

Source: `core/database.py` (646 lines) + `docs/developer-guide/veri-katmani.md` §3 (verified in this tree):

1. **There is no migration system.** There is zero `CREATE TABLE` in `core/database.py`. Tables were created externally in Oracle; column lists are inferred from `INSERT/MERGE` statements.
2. **The only working idempotent DDL pattern:** `_ensure_channel_cache_columns` (`core/database.py:230-240`): tries `ALTER TABLE … ADD (…)`, silently passes on `ORA-00955` ("already exists"), logs other errors but does **not raise**. `Database.init(ensure_schema=True)` (`:181,218-219`) calls it. `web/api/main.py` repeats the same ALTER in lifespan.
3. **`CREATE TABLE IF NOT EXISTS` does not work in Oracle** and `_translate_query` does not translate it (the `bot_commands_registry` table broke for this reason in the past; `main.py:670` still carries this syntax and its error is logged and swallowed).
4. **`TABLE_PRIMARY_KEYS`** (`core/database.py:52-74`, 21 tables): is not a schema definition; it is used only as a PK list in `INSERT OR REPLACE → MERGE` translation. If a new table is added, it must be registered here too.
5. Pool: `oracledb.create_pool_async(min=2, max=20, increment=2, …)` (`:205-215`). Every `execute/fetchone` acquires a connection.
6. Example tables for user/global data: `user_cache(user_id, username, avatar_url, updated_at)` — the `update_user_cache` MERGE (`:508-524`) updates only name/avatar; an example of per-user singular settings: `private_voice_settings(user_id PK)` (`TABLE_PRIMARY_KEYS:59`, CRUD: `Commands/private_voice.py:106,136,256,288,321,647`).
7. Per-guild settings-table pattern: `log_settings`, `db_log_settings`, `level_settings`, `ticket_settings`, `suggestion_config` — all with `guild_id` PK, and the pattern of creating a default row with `INSERT OR IGNORE (guild_id)` when no row exists is widespread (e.g. `Commands/administration/settings.py:22`, `core/database.py:442`). **There is no generic `guild_settings` table.**

### 2.5 Query cost of the prefix flow (measured pattern)

`main.py:857` `on_message`: on **every message** (whether a command or not) it runs `bot.db.fetchone("SELECT 1 FROM bot_bans WHERE user_id=?")` (`:863-872`), then `bot.process_commands(message)` (`:873`).

Result: adding "query the language on every message" to the prefix path would double the existing Oracle load, and it is wrong — the language is needed only **while a command reply is being produced**. That is why the cache in §5.4 is mandatory.

### 2.6 discord.py 2.7.1 capabilities (verified in the installed version)

`requirements.txt:2` → `discord.py>=2.3.2`; verified by introspection on the installed **2.7.1** in the environment:

- The `discord.Interaction.locale` and `.guild_locale` fields exist (on every slash interaction the user's Discord client language + guild language arrive). Prefix messages have no `interaction` → locale information can only come from DB/cache.
- `discord.app_commands.locale_str(str, **extras)` — marks a string as "translatable"; translation happens at `CommandTree.sync()` time.
- The `discord.app_commands.Translator` abstract class: `translate(string: locale_str, locale: Locale, context) -> str | None` (async), `load()`/`unload()` hooks. The `Command` marker has an `auto_locale_strings` parameter.
- The `discord.Locale` enum lists Discord's ~74 supported languages (`en-US`, `tr`, …).

> ⚠️ Note: the `Translator` bridge covers only **slash description/name localization** (the sync payload); it does not cover runtime bot replies. Two separate mechanisms, both fed from the same JSON files (§7.3).

### 2.7 Onboarding / setup surfaces

- The setup wizards are in `Commands/administration/setup.py`: 16 `View` classes, 61 `ctx.send/send_message/Embed(` calls; hardcoded TR labels are dense, such as `SelectOption(label=…, description=…)` labels (`:103-111`) and `Modal(title=…)` (`:569,777`).
- The `Settings` cog (`Commands/administration/settings.py:10`) hosts the log-settings commands; a guild-default language choice can be added there or as a button in the setup panel (§7.2).
- The `Commands/onboarding.py` / `HelpTourView` mentioned in the GRUP-6G document **does not exist in this tree** (grep 0 results) — the relevant branch does not appear to have been merged yet. When the onboarding injection point is ready, it must be bound with the same pattern as `MyHelp` (`main.py:249`).

---

## 3. Core Design: `core/i18n.py` Contract

### 3.1 Separation of responsibilities

| Layer | Responsible | DB? |
|--------|---------|-----|
| `core/i18n.py` — pure translation: file loading, key resolution, parameter filling, normalization, fallback | this card's recommendation | **No** (pure functions + memory) |
| `core/i18n_store.py` (or `core/database.py` methods) — user/guild preference read/write + TTL cache | §5 | Yes |
| Cog calls | `from core.i18n import t` / `ctx.t(...)` — key + parameters only | — |

Rationale for separating the DB from the pure layer: (a) unit tests run without Oracle (repo pattern: `tests/dbtools.py` runs without a live DB, `ensure_schema=False`); (b) a translation lookup must stay synchronous and under a millisecond — existing cog bodies produce synchronous strings.

### 3.2 Proposed API

```python
# core/i18n.py (contract draft — no code was written in this card)
SUPPORTED_LOCALES = ("en", "tr")          # MVP; new language = new json file
DEFAULT_LOCALE = "en"                      # last link in the chain
PLACEHOLDER = re.compile(r"\{(\w+)\}")     # parameterized text (§4.3)

def normalize_locale(raw: str | discord.Locale | None) -> str:
    """'tr-TR'/'tr'->'tr'; 'en-US'/'en-GB'->'en'; unsupported/None->'en'."""

def t(key: str, locale: str | None = None, **params) -> str:
    """
    Key resolution order: (locale) -> 'en' -> the key itself.
    Parameter: "{user} {count} puan kazandı" + params={"user":…, "count":…}
    A missing parameter does not raise KeyError; the placeholder stays as-is + a one-time log.
    Missing key: falls back to EN; if also missing in EN, returns the key + a one-time warning.
    """

def plural(key: str, count: int, locale: str | None = None, **params) -> str:
    """key + the language's plural suffix (tr: single form; en: _one/_other) — §4.4."""

def has_key(key: str, locale: str) -> bool: ...        # test and coverage tool
def reload_locales() -> None: ...                       # hot reload in dev (env flag)
```

**Call pattern (target):**

```python
# inside the cog — locale is computed once from the resolution chain (§6) and carried
loc = await resolve_locale(bot.db, user_id=ctx.author.id, guild_id=ctx.guild.id,
                           interaction=ctx.interaction)   # store layer (§5.4)
await respond(ctx, embed=success_embed(t("mod.ban.done.title", loc),
                                        t("mod.ban.done.body", loc, user=member)))
```

Note: `resolve_locale` is async (DB/cache) but `t()` is synchronous and pure — text production does not block in the command body. A convenience wrapper over `ctx` (`ctx.t`) can be added at bot startup as a thin property patch on the `commands.Context` class; the core contract does not depend on it.

### 3.3 Locale file structure (JSON)

```jsonc
// locales/tr.json
{
  "errors": {
    "command_not_found": "❌ Komut bulunamadı!",
    "missing_argument": "❌ Eksik argüman: `{param}`",
    "missing_permissions": "❌ Bu komutu kullanabilmek için şu yetkilere sahip olmalısınız: **{perms}**"
  },
  "embed": { "usage_title": "ℹ️ Kullanım", "usage_body": "Komut şu şekilde kullanılır:" },
  "mod": { "ban": { "done": { "title": "✅ Kullanıcı Banlandı", "body": "{user} sunucudan banlandı." } } },
  "economy": { "daily": { "reward": "{amount} coin günlük ödülünü aldın!" } }
}
```

Key rule: **dot notation, field-hierarchical** (`errors.command_not_found`). There is no string concatenation on the code side; `t()` walks the nested dict. `en.json` is the source language — a new key is added to EN first (see the §9 process rule).

---

## 4. Language File Format: JSON vs gettext

| Criterion | JSON (recommended) | gettext (.po/.mo) |
|--------|-----------------|---|
| Compile step | None — the file is read directly | `.mo` compilation via `msgfmt` is required; enters the CI/deploy step |
| Toolchain (repo state) | stdlib `json` suffices | `gettext` exists in stdlib but `.po` editing/extra tools (xgettext, Weblate, etc.) are not in the repo's current flow |
| Plural rules | Manual: `_one/_other` suffix; **single form in TR** (no plural suffix: "5 coin" / "1 coin"), 2 forms suffice in EN | `ngettext` is grammatically correct (CLDR plural forms); but the gain is zero in the MVP languages (en+tr) |
| Parameters | `{name}` placeholder — existing code is already f-string/format-heavy | `%s`/`%(name)s` — distant from the existing f-string pattern |
| Diff/review | Human/text diff; the translator writes JSON directly | `.po` is also text but msgid fuss / context lines are noisy |
| Dead-key detection | Key-set comparison = a simple set difference (with a test) | Requires `msgattrib` |
| Discord slash `Translator` bridge | `translate()` reads from JSON — the bridge is us, no problem | Same |

**Decision: JSON.** gettext's only serious advantage (complex plural rules: Russian 3 forms, Arabic 6 forms) does not kick in for the MVP language set (en+tr); if a new language is added, plural selection is extended with the rule table inside `plural()` (§4.4). If needed, the file format can change behind the bridge — cogs talk in keys, not formats (the §3.1 separation provides this flexibility).

### 4.3 Parameterized texts

- Contract: `{param}` placeholders; values are converted to `str()` by the caller (numbers are not formatted inside `t()` — thousands separators etc. are the caller's job, e.g. `f"{amount:,}"`).
- Missing parameter → the placeholder stays in the text + a one-time `log.warning` per key. An unknown/malformed format string never raises an exception (a bot reply never crashes).
- Discord markdown (`` ` ``, `**`) is free in the translation file; the key owner writes the text as-is.

### 4.4 Plural

Rule: in the translation file, next to the base key, conditional suffixes:

```jsonc
{ "level": { "xp_gain": "{amount} XP kazandın!" } }              // tr: single form
{ "level": { "xp_gain_one":  "You gained {amount} XP-less point!" ,
             "xp_gain_other": "You gained {amount} XP points!" } }
```

`t_plural(key, count, …)` selection is made from the language table after `normalize_locale`: `tr → no form`, `en → count==1 ? _one : _other`. When a new language is added, a rule is added to the table; the key-set test (§9) catches a missing form.

---

## 5. DB: Storing User and Guild Language Preferences

### 5.1 User preference — new table `user_preferences`

```sql
CREATE TABLE user_preferences (
    user_id        VARCHAR2(20)  PRIMARY KEY,     -- Discord snowflake (string, repo pattern)
    locale         VARCHAR2(10)  NOT NULL,        -- 'tr' | 'en' (normalized)
    locale_source  VARCHAR2(10)  DEFAULT 'explicit' NOT NULL,  -- 'explicit' | 'auto'
    updated_at     TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL
);
```

> ⚠️ DDL execution form (§2.4-1/3): Since there is no migration infrastructure in the repo, the table is either (a) created externally in Oracle (the path recommended by the data-layer document), or (b) attempted at startup by extending the `_ensure_channel_cache_columns` pattern: `CREATE TABLE user_preferences (…)` → `ORA-00955` is swallowed. **`IF NOT EXISTS` is not written.** Recommendation: (b) — `_ensure_i18n_tables()` inside `Database.init`; the error is logged, bot startup is not blocked (§9 fallback).

**Why not a column on `user_cache`?**

| | `user_cache.locale` column | `user_preferences` table (recommended) |
|---|---|---|
| Data lifetime | Cache table: the startup bulk sync (`main.py` bg_sync_cache, `role_sync.py:82`) rewrites every row; the MERGE updates only name/avatar but the table semantics are "temporary cache" | Persistent preference data; survives even if the cache is cleared |
| ID matching | `user_cache` is global (guild-free) — language is global too, compatible | Same |
| Cost | 1 read per row (same) | PK lookup (same) |
| Risk | For a user with no cache row (not yet synced) the preference is lost; if the `deleted_at` soft-delete pattern (`channel_cache`) spreads to this table it could be overwritten by mistake | Next to none |

The preference is **global to the user** (carries across guilds) — the DESIGN CAPITAL chain requires this ("user preference" is not bound to a guild). The `private_voice_settings` pattern (a singular settings table with `user_id` PK) is the direct precedent.

**Why the `locale_source` column exists:** so that when `interaction.locale` is auto-saved on slash (K6), the user's **explicit** choice made via `/language` is not overwritten. Auto-save rule: no row → write; row exists and `source='auto'` → update; row exists and `source='explicit'` → **do not touch**. Thus, even if the Discord client language changes, the user's deliberate choice is preserved; a user who never chose gets the current client language on every slash.

### 5.2 Guild default — new table `guild_preferences`

```sql
CREATE TABLE guild_preferences (
    guild_id       VARCHAR2(20) PRIMARY KEY,
    default_locale VARCHAR2(10) DEFAULT 'en',     -- NULL = not set (chain falls back to EN)
    updated_at     TIMESTAMP    DEFAULT SYSTIMESTAMP NOT NULL
);
CREATE TABLE user_preferences_key_...  -- (see §5.1)
```

On the `DATABASE` side, two entries are also added to `TABLE_PRIMARY_KEYS` (`core/database.py:52-74`): `"user_preferences": ["user_id"], "guild_preferences": ["guild_id"]` — otherwise `INSERT OR REPLACE` translation produces a MERGE with the wrong PK.

An alternative on the guild side was considered: adding a `default_locale` column to `log_settings`. **Rejected:** the log table belongs to the log subsystem; the same column would be needed in the level/ticket tables too, and each would mean a separate ALTER + ORA-00955 management. A single generic table, even though it looks off-pattern, means less total maintenance (§2.4-7: there is no generic table today, but as the number of subsystems grows, this pattern debt grows).

### 5.3 Read/write methods (contract)

```python
# inside core/database.py or core/i18n_store.py
async def get_user_locale(user_id) -> tuple[str, str] | None   # (locale, source)
async def set_user_locale(user_id, locale, source) -> None    # MERGE (INSERT OR REPLACE translation is used)
async def get_guild_locale(guild_id) -> str | None
async def set_guild_locale(guild_id, locale) -> None
```

The write path goes through the existing translation layer: `INSERT OR REPLACE INTO user_preferences (user_id, locale, locale_source) VALUES (?, ?, ?)` — if the PK is registered in `TABLE_PRIMARY_KEYS`, `_translate_query` translates this into an Oracle MERGE (`core/database.py:278-307`).

### 5.4 Query cost — TTL cache requirement

**Measurement frame:** Pool max=20 connections (`:205`). The prefix flow does 1 fetchone per message (§2.5). If language resolution queried on every message, the load would be 2×; with a per-command+cache approach it is practically ~0.

Proposed layer (inside the store, on the `Database` object or at module level):

```python
_user_locale_cache:  dict[str, tuple[str | None, float]]   # user_id -> (locale, expiry)  ; None = negative cache
_guild_locale_cache: dict[str, tuple[str | None, float]]
USER_TTL = 600        # 10 min
GUILD_TTL = 1800      # 30 min (admin rarely changes it)
```

- **When it is read:** Only while a command reply is being produced: (a) on slash, when the `bot.tree` interaction check / command body calls `resolve_locale()`; (b) on prefix, not before `get_context`/`process_commands` — when the command body needs it. `on_message` is not touched (the bot_bans query in §2.5 is not used for language).
- **Negative cache:** A user with no preference is cached too (`None`, with TTL) — otherwise every command is a miss → a query.
- **Cache invalidation at write time:** After `/language` and the guild-default setting are written, the relevant key is updated immediately (without waiting for the TTL).
- **DB error case:** If the query raises an exception, log it, fall one level down the chain (`en`), and store a short-TTL (60s) negative entry in the cache — during an Oracle outage, every command does not wear out the pool and the bot keeps running in EN.

---

## 6. Locale Resolution Chain

```
1. user_preferences.locale          (if explicit, always; if auto, the saved value)
        │ otherwise
2. guild_preferences.default_locale (if there is a guild; skipped in DM)
        │ otherwise
3. interaction.locale               (ONLY on slash; and a SAVE trigger rather than a resolution link — K6)
        │ otherwise / unsupported language
4. "en"                             (DEFAULT_LOCALE — always supported)
```

Important distinction (step 3): `interaction.locale` enters the chain not as a resolution link but as an **auto-save trigger**: on the first slash interaction the normalized locale is written to `user_preferences` with `source='auto'`; from that moment it is read at step 1. Thus the chain remains exactly the three links of the DESIGN CAPITAL and prefix/slash behavior stays consistent.

### 6.1 Normalization

`interaction.locale` arrives as a Discord `Locale` enum value (`'tr'`, `'en-US'`, `'de'`…). `normalize_locale`: primary language code before `-`/`_` → that code if it is in `SUPPORTED_LOCALES`, otherwise `'en'`. An unsupported language (e.g. `de`) is not saved; the user sees EN and no auto-save row is written (otherwise, once support opened later, the old `de` would again fall to EN in normalization — harmless but dirty).

### 6.2 Flows

**Slash:** `interaction` → (tree-level check or `resolve_locale(interaction=…)`) attempt auto-save (write if no row/'auto'; DB/cache cost once per user per TTL thanks to the §5.4 cache) → resolve the chain → reply with `t()`.

**Prefix:** no `interaction` → user preference from cache/DB → guild default → EN. Helper: it is recommended to compute a `ctx.locale` property on `Context` (once, in the bot, via `get_context` override) and carry it into commands; the cog body does not re-resolve for every text.

**DM:** The guild link is skipped; user preference → EN.

**System/event messages** (level-up notification, log embeds): if there is no target-user context, guild default → EN. In messages "attributed to a user", such as level-up notifications, the target member's preference can be used (§8 note).

---

## 7. Command Surface: `/language` and Guild Default

### 7.1 User command (recommendation)

```
f.language                /language                 → shows your current language (ephemeral)
f.language tr             /language lang:tr         → saves the preference and confirms in the new language
f.language en             /language lang:en
```

- Hybrid command (`@commands.hybrid_command(name="language", …)`) — the command name stays EN (capital rule). The parameter is `en`/`tr` via `app_commands.choices` (labels in the language's own name: "English", "Türkçe" — the Discord pattern).
- The write is `set_user_locale(user_id, locale, 'explicit')` + cache invalidation; the confirmation message is printed **in the new language** (the user verifies by seeing the language they chose).
- Parameterless call: also shows the source of the preference ("Türkçe (seçiminiz)" / "Türkçe (Discord istemci dilinizden alındı)" / "Sunucu varsayılanı: …") — this transparency explains the auto/explicit distinction in §6 to the user.

### 7.2 Guild default (admin)

Two candidate surfaces, **both recommended** (both bind to the same store methods):

1. `f.language guild <tr|en>` subcommand — `administrator` permission requirement (`core/checks.py` pattern); wrong permission goes through `CommandNotAllowed`.
2. A button/dropdown in the setup panel — a "Sunucu Dili" section following the `LogSetupView` pattern in `Commands/administration/setup.py`. The panel card is in I18N-2+ scope; this card only fixes the store contract.

### 7.3 Localization of slash descriptions (`Translator` bridge)

Discord slash descriptions are part of the command definition and are uploaded to the server **statically** at `tree.sync()` time. They cannot be changed per user at runtime. discord.py's solution (§2.6): if a description is marked with `app_commands.locale_str("…")`, during sync `Translator.translate(string, locale, context)` is called for every supported language and the Discord client shows the description in the user's language.

Recommendation:

```python
class KumihoTranslator(app_commands.Translator):
    async def translate(self, string, locale, context):
        # in name context: command names stay EN -> return string.message as-is
        # in description/parameter context: key -> text from locales/{locale}.json
```

- The `translator` assignment to `bot.tree` is made in `setup_hook`, before the existing `tree.sync()` call (`main.py:484-487`) (bot object `main.py:489`).
- In hybrid commands, `description=` is used in both prefix help and slash sync: the slash side requires the `locale_str` mark; if it is not marked, Translator is not called. During migration, every hybrid command's description is pulled into the `locale_str(t("cmd.<name>.help"))` pattern — the name is never marked (capital rule).
- The `bot_commands_registry` table (`main.py:670+`) stores `cmd.short_doc` for the web panel; if the panel's language is handled separately, this column turns into a TR/EN key. Out of this card's scope (§10).

---

## 8. Injection Points Map

Ordering is by each step's ability to merge independently: infrastructure first, then surface-by-surface migration.

| # | Point | Location | Touch |
|---|-------|-------|---------|
| 1 | Core | new `core/i18n.py` + `locales/{en,tr}.json` | §3-4 contract; pure unit tests |
| 2 | Store + schema | `core/database.py` `_ensure_i18n_tables()` + `TABLE_PRIMARY_KEYS` entries; TTL cache | §5 |
| 3 | `/language` + guild default command | new cog (or addition to `Commands/administration/settings.py`) | §7.1-7.2 |
| 4 | Prefix error layer | `main.py:745` `_handle_command_error`, `:810` DM fallback | ~10 hardcoded TR → keys; locale = `resolve_locale(ctx.author, ctx.guild)` |
| 5 | Slash error layer | `main.py:826` `on_app_command_error` | Same keys; locale chain via interaction |
| 6 | Permission-denial texts | `core/checks.py` raise points | An exception carrying a key instead of text: `CommandDisabled(key="errors.command_disabled")`; the handler prints `t(key, locale)`. Since the locale is unknown at raise time, this conversion is mandatory |
| 7 | Embed core | `core/embed.py:186` `usage_embed` | Title/body/field name to keys; `standard_embed/success/error` untouched (text comes from the caller) |
| 8 | Footer | `core/embeds.py:56` | Do not touch: `"Kumiho • /{command}"` — command name EN, brand name fixed; nothing to translate |
| 9 | `/help` panel | `main.py:249` `MyHelp`, `:70` `HelpPagesView` | The panel is already half-EN (§2.2): body texts to keys, `command.short_doc` usage to `t("cmd.<name>.help", loc)` |
| 10 | Slash description + Translator | hybrid command definitions + translator assignment before `main.py:484` `tree.sync()` | §7.3; names are not marked |
| 11 | Setup/onboarding panels | `Commands/administration/setup.py` (16 Views), `settings.py` log command texts | Final phase; Views render with `interaction.locale`/user preference (§6.2). Panel button/dropdown labels are produced with `t()` at render time |
| 12 | Cog bodies | all of `Commands/*.py` | Cog migration; per file, key extraction + registration in en.json. `Events/*` event messages are included (level-up notification, etc.) |

**`core/responses.py` note:** a locale is **not added** to the `respond()` signature. The text-production point is always in the caller's hands; `respond` only carries. The place carrying the locale is the command context (`ctx.locale` / the `resolve_locale` result via `interaction`, computed once and kept in a variable through the body).

---

## 9. Risks, Fallback and Test Strategy

### 9.1 Fallback rules (none of them should crash the bot)

| Situation | Behavior |
|-------|----------|
| Key missing (in the target language) | Fall to EN ✔ |
| Key missing in EN too | The key itself is printed + a one-time warning (no spam) |
| Parameter missing | Placeholder stays + a one-time warning |
| JSON file corrupt/missing | Bot startup: continue with an embedded minimal EN set + error log (prefer degrade over fail-fast at startup; the file is read during hybrid-module import) |
| Table missing / Oracle error | `_ensure` logs, does not raise (existing pattern); reads fall to EN, 60s negative cache |
| Unsupported locale (`de`) | EN; no auto-save row is written (§6.1) |

### 9.2 Process rule (translation integrity)

- **en.json is the source language.** A new key is added to EN first; if TR is missing, the §9.1 fallback kicks in but the test (§9.3) goes red.
- CI test: the `en` and `tr` key sets must be exactly the same (except plural suffixes — `_one/_other` are not sought in `tr`).

### 9.3 Test proposal (`tests/test_i18n.py`, new)

Repo pattern: flat pytest files under `tests/`, pure unit tests without a live DB (`tests/dbtools.py`, `test_command_docstrings.py` examples). Proposed test groups:

1. `normalize_locale`: `tr-TR→tr`, `en-GB→en`, `de→en`, `None→en`, `Locale.turkish→tr`.
2. `t()` fallback chain: absent in tr → en, absent in en → key; parameter filling; no exception on a missing parameter.
3. `plural()` selection rules (tr single form, en one/other).
4. Key-set equality (en vs tr) — the §9.2 gate.
5. Store cache: TTL/negative-cache/invalidate behavior with a fake DB (DB-free fake pool).
6. Auto-save rule: does not auto-write while an explicit row exists.

### 9.4 Open questions (not decided in this card)

1. **The web panel's language** (`web/dashboard`, `bot_commands_registry.description`): Out of this card's scope; the panel belongs to a separate i18n card. Writing a key into the registry column must be decided in the panel card.
2. **The first supported language set**: `en + tr` recommended (existing content is TR, capital rule is EN fallback). Expansion according to the markets the bot grows into is §10.
3. **User-preference privacy**: A global preference carries across guilds; the `/language` detail shows this transparently to the user (§7.1). For KVKK/GDPR purposes a language preference is not sensitive data, but the right to erasure must be bound to the general "delete my data" flow (future work).
4. **`HelpTourView`/onboarding**: Absent in this tree (§2.7); when the relevant branch merges, it must be added at §8 row 11.

---

## 10. Implementation Order Proposal (next cards)

1. **I18N-2 — Core + store**: `core/i18n.py`, `locales/*.json`, `Database` methods, `_ensure_i18n_tables`, `TABLE_PRIMARY_KEYS` entries, TTL cache, unit tests. (Product behavior unchanged.)
2. **I18N-3 — `/language` command + guild default**: §7.1-7.2, auto-save hook (tree interaction check).
3. **I18N-4 — Error + embed core migration**: §8 rows 4-7, `usage_embed`.
4. **I18N-5 — `/help` + Translator bridge**: §8 rows 9-10; slash descriptions are localized at sync.
5. **I18N-6+ — Cog body migration**: one card per module; setup panels (§8-11) last.
6. **Panel i18n** (separate series): `web/dashboard` + registry descriptions.

---

## Appendix A — Verified Evidence Summary

- There is no `core/i18n.py`; a search for `i18n|locale|gettext` in `core/`, `main.py`, `Commands/administration/` returns 0 results.
- `core/database.py`: pool `:205-215`, `_ensure_channel_cache_columns :230-240`, `TABLE_PRIMARY_KEYS :52-74`, `update_user_cache :508-524`; no `CREATE TABLE` (§2.4, consistent with `docs/developer-guide/veri-katmani.md` §3.2).
- `main.py:857-873` a `bot_bans` fetchone on every message; `:745` prefix handler, `:826` slash handler, `:249` `MyHelp`, `:484-487` `tree.sync()`, `:670+` registry.
- `core/embed.py:186` `usage_embed`; `core/embeds.py:56` footer; `core/responses.py:19` `respond`; `core/checks.py` raise texts.
- Introspection at setup: discord.py 2.7.1, `Interaction.locale/guild_locale`, `app_commands.locale_str`, `Translator.translate(string, locale, context)`, `Locale` enum present.
- `Commands/administration/setup.py`: 16 Views, 61 send/Embed calls (grep count).
- `HelpTourView`, `guild_settings`: 0 results in this tree.
