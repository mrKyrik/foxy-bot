# I18N-4 — Research on admin server language and migration policy

> Status: research complete (doc-only). No code change was made in this card; the §9 implementation draft is input to later cards.
> Scope: the admin choosing the server default language (setup panel + authorization), language setting from the web panel, the language a visiting user sees, migration for existing guilds, log/settings DB effect.

## DESIGN CAPITAL (unchanging, all I18N cards)

- All command names (prefix + slash) will stay **English**; descriptions and bot replies will be in the user's language.
- Language chain: **user preference** (chosen with `/language`) **> server default language** (chosen by the admin) **> English**.
- In slash, `interaction.locale` can be automatically saved as the user preference (details and decision in I18N-3; the only touchpoint in this document is §5.3).

**This document's one-sentence recommendation:** Server language is kept in log/settings in a new small `guild_settings(guild_id, language)` table; in Discord a new "Dil" sub-view is added to the `f.setup` panel, on the web a block is added to `SettingsPage`; existing guilds are **backfilled as `tr`** at migration instead of silently falling back to EN, and a one-time bilingual announcement is sent.

---

## 1. Current state (code-evidenced)

| Topic | Current state | Evidence |
|---|---|---|
| Bot language | Entirely fixed Turkish; `locale`/`language` usage in code is **zero** | repo-wide scan: no `interaction.locale`/`preferred_locale` usage (only the TR-only warning at `docs/slash-migration/supervisor_check.py:91-92,263-265`) |
| General guild settings table | **None.** Every module writes to its own table per guild: `log_settings`, `db_log_settings`, `ticket_settings`, `level_settings`, `suggestion_config`, `private_voice_hubs`… | `core/database.py:52-74` (`TABLE_PRIMARY_KEYS`, all keyed by `guild_id`) |
| `log_settings` ↔ `db_log_settings` | Bilateral sync: the Discord side carries the channels, the web side carries the switches; every write goes to both (errors swallowed and logged) | `Commands/administration/setup.py:58-62,80-84`; `web/api/main.py:1681-1693` |
| Reset behavior | The "Fabrika Ayarları" row **deletes**: `DELETE FROM log_settings` + `db_log_settings` | `Commands/administration/setup.py:207-218` |
| Schema (DDL) | There is no `CREATE TABLE` for these tables in the repo (pre-existing in Oracle). Column-adding pattern: idempotent `ALTER … ADD` at startup, `ORA-00955` swallowed | `core/database.py:218-219,230-240` (`_ensure_channel_cache_columns`); exception: `main.py:670-684` registry table |
| Setup panel entry | `f.setup` prefix command, `@kumiho_check("owner")`; underneath a single 9-option `Select` + a separate permanent (`timeout=None`) View per system | `Commands/administration/setup.py:1400-1413,1494-1521` |
| Web settings | `GET /api/settings/{guild}` (switch+channel+ticket combined), writes with `verify_write_access` | `web/api/main.py:1520-1575,1667-1731` |

Key conclusion: there is no natural home for "server language"; either a column is added to an existing module table or a new table is opened. §7 discusses this and proposes a new table.

---

## 2. How does the admin choose the server language — setup panel integration

### 2.1 Proposed surface (no new slash command)

1. A single option is added to `SetupDropdown` (`setup.py:1400-1413`, 9 options today): `🌐 Dil / Language`, `value="language"`. Since Discord's `Select` limit is 25 there is no field problem; the existing pattern (`SetupMainView` → system View) is followed one-to-one.
2. New `LanguageSetupView` (permanent, `timeout=None` — like all other setup views):
   - Two-option `Select`: 🇬🇧 English / 🇹🇷 Türkçe; underneath an "Aktif dil: …" row (the `**Aktif Kanal:**` pattern in the existing `LogToggleView`, `setup.py:64-72`).
   - Callback: `defer` → `INSERT OR IGNORE INTO guild_settings` → `UPDATE language` → confirmation embed **in the new language** (the change's proof is visible on screen) + a single-line bilingual hint: *"Kişisel tercihiniz için `/language` · For your personal preference use `/language`"*.
3. Label/description texts are rendered in the admin's own language once the resolver is ready. During the migration period labels may stay bilingual; this is the only acceptable exception so the panel can explain itself.

### 2.2 Why not a new command

- The spirit of the GRUP card series is protecting command slots; language is already an admin-only configuration surface. If `f.setup` stays the single entry point, authorization control is centralized in one place (§3).
- There is also no name collision with the `/language` user command (I18N-3): one is a personal preference, the other a server default; if both appeared in the same panel the user could confuse them. The distinction is stated in one sentence in the confirmation embed.

### 2.3 Suggestion on first selection (seed)

A Discord guild's own setting `guild.preferred_locale` (discord.py `Guild` field; returns `en-US`, `tr`, etc.) — when the admin panel is first opened this **can be marked as the suggested option** — this is the community language the admin already chose in Discord server settings, and respecting it is a cheap win. But it must not be applied silently: admin confirmation + a log record (§7.4) are required. Decision owner: owner (§8).

---

## 3. Authorization boundaries — what does "admins only" actually mean?

### 3.1 Discord side: the `f.setup` gate

`setup_cmd` carries `@kumiho_check("owner")` (`setup.py:1511-1513`). The label is "owner" but the effective scope, per `core/checks.py:20-98` (`evaluate_kumiho_permissions`), is:

1. Bot owner (`OWNER_ID` env) — always passes.
2. Server owner (`guild.owner_id`) — always passes.
3. The special role/`is_enabled=0` record for `setup` in the `command_permissions` table, if any — if there is no role, fall through to step 4.
4. Everyone with `guild_permissions.administrator`.
5. If none of these, rejected.

So today **everyone with Administrator + people assigned the `setup` role from the panel** can open the panel. **Recommendation: keep the language view behind this gate, do not invent a new role definition.** The "admins only" request is already satisfied by existing behavior.

⚠️ Existing weakness (must not be repeated in the new view): sub-view callbacks do not re-audit the user (`LogToggleView` etc. — `setup.py:53-97`). Every member can click the panel message; protection rests only on the authority of the person who ran the command. Since language is a one-click write affecting the whole guild, a cheap second audit is recommended in the new callback: `evaluate_kumiho_permissions(..., "setup", "owner")` (or at least `interaction.user.guild_permissions.administrator`). Tightening the other views is out of this card's scope, a separate card topic.

### 3.2 Web side: two different gates

| Action | Gate | Who | Evidence |
|---|---|---|---|
| **Reading** settings | `verify_guild_access` | Anyone in `allowed_guilds` in the token; guild owner or a user/role assigned `read`/`write` in `panel_access_controls`; default `read` if neither | `web/api/main.py:300-351` |
| **Writing** settings | `verify_write_access` | `guild_permission ∈ {write, owner}` | `web/api/main.py:353-356` |
| Owner-only | `verify_owner_access` | Guild owner only | `web/api/main.py:358-361` |

Asymmetry note (acceptable, documenting is enough):

- A person who is an Administrator on Discord but left at `read` in the panel can change the language from Discord, cannot from the web.
- A person given the `write` role in the panel but not an admin on Discord can change it from the web, cannot open `f.setup` (unless specially assigned the `setup` role).

Both count as "authorized"; this is the existing model valid for all settings beyond language. **Owner-only (`verify_owner_access`) is not recommended for language** — it is consistent for a `write` user who writes switches/channels to also be able to write the language; it also sits closer to the Administrator breadth on the Discord side. The read gate (`read`) must never be sufficient for writing — that is why the §4 endpoint binds to the write gate.

### 3.3 DM / outside guild

Prefix `f.setup` is already meaningless outside a guild (it writes to the guild table); in the existing flow in DM `setup_cmd` sends a guild-less embed but callbacks assume `interaction.guild.id` — the language view must likewise be written to work only in guild context, with a graceful rejection in DM. There is no slash counterpart today; if one is added, the same rule applies.

---

## 4. Possibility of a language setting from the web panel — yes, it fits the pattern

Fully compatible with the existing pattern, no new architecture needed:

1. **Read:** an additive `"language": "en"|"tr"|null` field is added to the `GET /api/settings/{guild_id}` response (old dashboards ignore the field; `web/api/main.py:1575`). `null` = never selected → falls back to EN in the chain (after the §6 backfill, `null` normally does not remain in existing guilds).
2. **Write:** new `POST /api/settings/language/{guild_id}` (next to the existing toggle/channel/ticket POSTs, `web/api/main.py:1587,1667,1704`), with `verify_write_access`. Payload `{ "language": "tr" }`; server-side **whitelist validation** (400 outside `"en"|"tr"`) — exactly the `TOGGLE_COLUMNS`/`CHANNEL_COLUMNS` whitelist pattern (`web/api/main.py:1670-1671,1710-1711`). Never take a column name from the client as a string.
3. **UI:** a small "Sunucu Dili / Server Language" block (two-button selection) inside `SettingsPage.jsx` (774 lines; today log switches + private voice + ticket blocks). Adding it to `SettingsModal.jsx` is not required; the page is enough.
4. **Single source of truth:** both web and Discord write to the same `guild_settings` table (§7). The bilateral-sync debt in `log_settings`/`db_log_settings` is not carried here — language is one table, one row.

Cost note: the dashboard today is entirely fixed Turkish text (`SettingsPage.jsx` labels). Putting the language setting on the web does not make the panel itself multilingual; it only changes the bot's guild default. **The panel's own language is separate work** (I18N-1 architecture card) — out of scope in this card, and to avoid confusion the panel block ships with a bilingual label (same rationale as §2.1).

---

## 5. Which language does a visitor see? — the user's own preference or the server language?

The design-capital chain is clear: user preference > server language > EN. But "seeing" on Discord is not uniform; if the rule does not change by surface type, practical problems arise. Discussion:

### 5.1 One-to-one surfaces (ephemeral reply, DM, prefix error/reply messages)

- **Rule proposal: the chain applies as-is.** If a visitor made their own `/language` choice, they see Turkish even in an EN guild; if not, they see the guild language. This is what the capital already says and it is the right thing: the server language must not override a person who declared a preference.
- Plus: a TR user can use the bot in their own language in a foreign guild; the guild language becomes only the default for "those who have not chosen yet".
- Minus: in the same channel two members see the bot speaking two different languages. Since prefix command replies are written publicly to the channel, this contradiction becomes visible — but this is the natural cost of personalization; giving it up would break the chain.

### 5.2 Public / shared surfaces (the real debate is here)

Ticket panel, application form embed, suggestion panel, level-up announcement, giveaway announcement, voice room names, **embeds going to the log channel**: Discord sends a single message, everyone gets the same payload. Here:

- **User preference cannot dominate** — technically impossible (no per-viewer message) and not rational either: whoever refreshed the panel (the first person to press the button) would change the language for everyone; persistent views (like `timeout=None` in `setup.py`) redraw themselves on every interaction, so the language would flicker.
- **Proposal — "surface rule":** on shared surfaces only the **server language** (EN if none) is used. The chain is valid for one-to-one surfaces; shared surfaces are not an exception to the chain, they are its definition: there "the user" is not a single person.
- Log embeds are also in this category: a log is a shared record for staff; the preference of the member who triggered the event must not determine the log language (audit consistency). §7.3.

### 5.3 Effect of automatic `interaction.locale` saving on the chain (intersection with I18N-3)

Capital: in slash, `interaction.locale` can be taken and saved as the user preference. Its consequence for visitor behavior: **even a visitor who never said `/language` gains a personal preference from their Discord client language on first slash use.** Effects:

- Plus: a visitor using Discord in English in a TR guild sees bot replies in EN — adapted to their own environment.
- Minus / caution: in practice this means "server language" is in play only in prefix commands and for members who have never used slash. The guild language's effect narrows more than assumed; even if the admin sets the language to `tr` from the panel, most members see their client language. This is not wrong but **may contradict the admin's expectation** ("dili Türkçe yaptım, herkes İngilizce görüyor" — "I set the language to Turkish, everyone sees English"). The panel confirmation text should explain this in one line (e.g. *"Üyeler `/language` ile kendi dilini seçebilir"*).
- The decision is not here (I18N-3); this document only flags it from the admin-expectation angle: if automatic saving is applied, server language retains its importance because it is still the sole determinant on the §5.2 shared surfaces.

### 5.4 Summary matrix

| Surface | Winning language | Rationale |
|---|---|---|
| Ephemeral slash reply, error message | Personal preference > guild > EN | Single viewer |
| DM replies | Personal preference > guild > EN | Single viewer; if no guild context, personal > EN |
| Prefix command reply (public in channel) | Personal preference > guild > EN | Chain; contradiction accepted |
| Ticket/form/suggestion panels, level & giveaway announcements, room names | **Guild language** > EN | Single payload, many viewers |
| Log embeds (mod/msg/…) | **Guild language** > EN | Shared audit record, §7.3 |
| Setup panel (the admin themself) | The command runner's chain | The admin must manage in their own language; but since the panel represents the language to be set, the confirmation embed is in the new language (§2.1) |

---

## 6. Migration for existing guilds: what happens if the default is EN?

### 6.1 Today's reality

The bot today is **entirely Turkish** and existing guilds/users are accustomed to it as-is. Since the chain's last link is EN, in a guild with no setting ever made and no row, the language falls to EN. If nothing is done in the migration card:

- Existing TR guilds turn EN overnight: admins cannot read the `f.setup` panel, members are surprised, "the bot broke" perception and churn risk.
- Members with no personal preference ever saved (all of them — today there is no preference concept) are left unprotected; the chain's first link is empty at migration moment.

### 6.2 Proposed policy: backfill existing guilds as `tr`

1. **Backfill (one-time, idempotent):** as the i18n engine goes live, a `language='tr'` row is written to all known guilds. "Known guild" = those with a row in any settings table (`log_settings ∪ db_log_settings ∪ ticket_settings ∪ level_settings ∪ suggestion_config ∪ private_voice_hubs`) **or** guilds the bot is currently a member of (`bot.guilds` startup sweep). Both together are safest.
2. **New guilds:** a guild with no row falls to EN in the chain (per the capital). The optional §2.3 `preferred_locale` suggestion may be shown to the admin on first panel.
3. **One-time marker:** whether the backfill ran must be tracked with a version stamp (e.g. a sweep that does not touch `guild_settings`, runs once at startup + a log line; see the `core/database.py:230-240` idempotent ensure example for the pattern). Otherwise, at every startup a guild where management consciously chose EN could be pulled back to TR by mistake — since the backfill only writes to guilds **without a row** this is already safe, but the one-time intent is still logged.
4. **Guilds left out of scope:** a guild with no settings row at all that left while the bot was offline misses the backfill — but it is a guild not actually using the bot anyway; seeing EN is acceptable, noted as an open question in §8.

Rejected alternative: *"EN stays the default, the existing ones will get used to it via the announcement"* — a silent language change takes away the interface the user is used to; even if the announcement is unread, the effect happens. The backfill's cost is a single `INSERT OR IGNORE` sweep; its gain is that the migration is invisible.

### 6.3 Migration message (draft)

Target: **once** per guild, to the first suitable channel the bot can write to. Channel selection order proposal: system channel (`guild.system_channel`) if any; otherwise the configured mod log channel; otherwise DM to the guild owner. If no permission, skip silently (do not produce error spam). The text is bilingual — the message itself is also proof of the migration:

> 🌐 **Dil seçimi geldi / Language selection is here**
> Bot artık **[Sunucu dili]** ile konuşacak; komut adları aynı kaldı, `/language` ile kendi dilinizi ayrıca seçebilirsiniz.
> The bot will now speak **[server language]**; command names stay the same, and you can pick your own language with `/language`.

Timing: sent in the **same release** as the backfill; EN replies must not start appearing before the announcement (i.e. the announcement is the first moment the new language behavior is seen). For the small audience that set a personal preference early, the bridging sentence in the message is enough.

### 6.4 Stored content is not translated — admin expectation management

A language change affects only bot texts **produced from now on**. Already-written TR content stays in place:

- Channel names opened by quick setup (`setup.py:157-167`: "📝-mesaj-log" etc.) — if quick setup runs again in the new language, channels in Discord are **not renamed**, new categories/channels are opened (duplication risk). The admin must be warned in the document; automatic rename is not this card's job.
- Ticket panel title/description defaults (`setup.py:338-340` TR) and stored `panel_title`/`panel_desc` values.
- User/admin contents written to the DB such as form titles, suggestion channel texts.

One-line note proposal for the language confirmation embed in the panel: *"Mevcut kanallar ve kaydedilmiş metinler olduğu gibi kalır."*

---

## 7. Effect of the language choice on the log/settings DB

### 7.1 Proposed table: `guild_settings(guild_id PK, language VARCHAR2(10))`

| Criterion | New `guild_settings` table (proposed) | Column in `log_settings` |
|---|---|---|
| Ownership | Language is a guild setting, not the log module's; same pattern as ticket/level tables (`core/database.py:64-67`) | Log reset (`DELETE FROM log_settings`, `setup.py:210`) would also delete the language — the user does not expect resetting logs to lose the language |
| Sync debt | One table, one-writer rule (Discord+web same table) | One more column in the `log_settings`↔`db_log_settings` bilateral sync; the asymmetry seen in channel columns (`web/api/main.py:1704-1731` writes only to `log_settings`) would repeat here |
| Row existence | `INSERT OR IGNORE … (guild_id)` pattern ready everywhere (`setup.py:176`, `web/api/main.py:1682`) | Every module creates its row separately; language must have a single owner |
| `TABLE_PRIMARY_KEYS` entry | Add `guild_settings: [guild_id]` (`core/database.py:52-74`); the Oracle MERGE upsert uses this list (`core/database.py:294`) | No change needed |

Value `VARCHAR2(10)`: Discord locale strings (`en-US`, `en-GB`, `pt-BR`…) are short; but **the stored value must be the normalized code** (`en`/`tr`), not the raw locale. The resolver reduces `interaction.locale` or `guild.preferred_locale` to the base language code when they arrive (unknown base → fall one step down the chain). Thus the stored value always stays in the same space as the catalog key (I18N-1).

Schema creation: these tables have no DDL in the repo (§1); for the new table there are two paths — (a) `CREATE TABLE IF NOT EXISTS` at startup + idempotent ensure (`main.py:670` pattern), (b) manual DDL left to a migration card. **This document only recommends; the DDL decision and its timing belong to the I18N-5 (migration plan) card.** Not adding columns to existing tables minimizes the touch surface on the live Oracle.

### 7.2 Reset interaction

- Log "Fabrika Ayarları" does **not** delete the language (separate table = natural immunity). This is a feature: even if the admin resets the logs, the server language stays; if stated in the panel text, no surprise.
- No separate "reset" behavior is needed for language: returning to default is the same as the admin choosing EN from the panel. Deleting the row = falling to EN, but it is better not to leave a silent row-deletion path (accidental reset → mass language change).

### 7.3 Effect on log records

- **Historical logs do not change:** DB log rows and embed texts produced at the time stay in the language of the moment; no retroactive translation (both costly and wrong for audit-record fidelity).
- **New log embeds:** written in the guild language per the §5.2 surface rule — the personal preference of the member who triggered the event does not leak into the log. Thus the log channel stays consistent in a single language.
- **No language column is added to the log row:** log rows mostly carry code/IDs; human text is in the `details` field. A column with no reader benefit burdens every insert. The language change itself is recorded as an event (below), no per-row language stamp is needed.

### 7.4 Auditing the language change (audit)

The change is logged through existing channels; no new audit table is needed:

- On change from the Discord panel: if configured, an embed *"Sunucu dili {eski} → {yeni} ({actor})"* to the mod log channel (in the new language + bilingual title).
- On change from the web panel: the same record must also be written on the web side (if one of the two surfaces writing to the same table stays silent, the audit is incomplete). Practical path: the changing surface cannot write the log embed directly to its channel except through the Discord bot — since the web API can send messages with the bot token (`web/api/main.py:1636-1637` REST pattern) it is possible; but for simplicity, in the first version having the web change write only to the DB and leaving logging to a later improvement is also defensible. §8 open question.
- If there is no record (guild with no log channel configured) the change still succeeds; logging is best-effort, does not block the flow (consistent with existing sync error patterns: `setup.py:61-62`).

### 7.5 Performance / read path

Today every panel callback does a fresh `fetchone`; there is no cache layer. The resolver will also make a single query per interaction (`guild_settings` PK lookup) — same cost class as the existing pattern. If a cache is added later, one rule: **a language change invalidates the cache immediately** (the changing callback drops its own guild cache), otherwise the admin sees "I did it but it didn't work".

### 7.6 Relation to the user preference table (I18N-3)

The two tables are separate and do not write to each other:

- `guild_settings.language` — the admin's chosen default; **not copied** to the user table (if copied, the visitor would be locked to the guild language, killing the §5.1 flexibility).
- User table (I18N-3's subject) — the resolver's first link; automatic `interaction.locale` saving writes there (§5.3).
- Resolver order: user row → `guild_settings` row → EN. Absence of a row at any level means "fall one step down"; not an error.

---

## 8. Open questions requiring a decision (owner)

1. **Backfill scope:** as in §6.2, is it **all** guilds with "a row in any settings table + the bot is a member of" → `tr`? (Recommendation: yes.)
2. **`guild.preferred_locale` seed:** is showing it as the suggested option in the panel enough, or should it be applied automatically in a new guild without the admin choosing anything? (Recommendation: show it, apply on confirmation.)
3. **Surface rule (§5.2):** will the guild language winning on shared surfaces be standardized as the chain's single exception?
4. **Audit log on web change:** DB-only in the first version, or is a REST message to the mod log channel also included in the first version?
5. **Migration announcement channel:** is the system channel → mod log → owner DM order suitable (§6.3)?
6. **`interaction.locale` automatic saving** (I18N-3 decision): if applied, will the §5.3 explanation line be added to the panel confirmation text?

---

## 9. Implementation draft (input to later cards — no code in this card)

Order proposal (each step its own card; the DDL step binds to the I18N-5 migration plan):

1. **Resolver + table:** `guild_settings` ensure (idempotent, `core/database.py:230-240` pattern), `TABLE_PRIMARY_KEYS` entry, `resolve_language(user_id, guild_id)` helper (user → guild → `en`; unknown-code reduction). Test: chain priority + row absence + normalization unit tests.
2. **Discord panel:** "Dil" option in `SetupDropdown` + `LanguageSetupView` (§2.1), second authorization audit in the callback (§3.1 warning), confirmation embed in the new language. Test: unauthorized member click rejection, `INSERT OR IGNORE`→`UPDATE` flow.
3. **Web:** `language` field on `GET /api/settings/{guild}` + `POST /api/settings/language/{guild_id}` (`verify_write_access`, whitelist 400), language block in `SettingsPage.jsx`. Test: 403 for `read` user, 400 for invalid language, 200 for valid write (same as existing settings test patterns).
4. **Backfill + announcement:** one-time idempotent sweep (§6.2) and bilingual announcement (§6.3), in the same release. Test: guild with a row `tr`, without `en`; sweep in a second run does not overwrite an existing EN choice.
5. **Surface rule implementation:** shared-surface producers are bound to use the guild language, one-to-one replies the chain (the main i18n engine is I18N-1/2/3 scope; here only which resolution to call is determined).

---

*Research card I18N-4 (t_847504b5). Sources: `Commands/administration/setup.py`, `core/checks.py`, `core/database.py`, `web/api/main.py`, `web/dashboard/src/pages/SettingsPage.jsx`, `main.py`. No push/deploy, no product code changed.*
