# I18N-3: User Experience — Language Selection Flow Research

> Task: t_21377804 (I18N-3) · Document: `docs/night-shift/i18n-research/03-ux-dil-secimi.md`
> Scope: Methods for letting the user choose a language and risks of confusion.
> This is a **research document**; product code was not changed. Recommendations are collected in §7.
> Date: 2026-12-12

## 0. Design capital and current state

**Design capital (fixed for all I18N cards):**

- All command names (prefix + slash) stay **English**; descriptions and bot
  responses will be in the user's language. Command names are not localised
  (`name_localizations` is not used); localisation happens only in
  `description_localizations` and response texts.
- Language resolution chain: **user preference** (chosen via `/language`)
  > **server default language** (chosen by admin) > **English**.
- In slash commands, `interaction.locale` can be saved as the user's language preference.

**Verified current state on this worktree base (ec321a4):**

- `interaction.locale` / `guild_locale` code is used nowhere;
  `name_localizations` / `description_localizations` do not exist either
  (`docs/slash-migration/SUPERVISOR.md` P2-8: "Yerelleştirme (locale) yok").
  So the language selection flow will be added entirely from scratch; there is no backward-conflict risk.
- Existing slash command names are still Turkish in places (`/komut-kapat`,
  `/form_olustur` …). Converting these to English is within the scope of the slash migration cards;
  this document only solves the "let the user choose a language" layer.
  The English command names in the examples (`balance`, `daily`, `leaderboard`,
  `rank`, `ping`, `userinfo` …) are real names that are already English in the code
  (`Commands/economy.py:582,754,2341`, `Commands/leveling.py:753`,
  `Commands/utils.py`).
- The button/select UX pattern is ready: `HelpPagesView`
  (`main.py:70-246`) uses a 120 s `timeout`, an ownership check
  (`interaction_check`, `main.py:150-157` — ephemeral rejection message when someone else clicks)
  and message deletion in `on_timeout`. `ModConfirmView`
  and the setup views follow the same ownership pattern
  (`Commands/administration/moderation.py:1429ff`, `setup.py:22ff`).
  Language selection views must follow exactly this pattern; no new pattern is invented.
- **`f.tur` does not exist on this base.** The onboarding tour is planned in the GRUP-6G card
  (`Commands/onboarding.py` + `HelpTourView`, `/tur` slash command).
  The proposals in §2 are written on top of that plan; without the tour card being implemented,
  the flow in §2 cannot be integrated into the tour (dependency note).

**Resolution rule (proposed, common to all sections):**

```
resolved language =
  1. user preference (saved, source='user' — via /language or the tour)
  2. server default language (saved, guild setting)
  3. if slash, interaction.locale (if mapped to a supported language)
  4. if prefix, temporary: en (locale is not available in prefix)
  5. English (default)
```

Note: item 3 enters the chain not as "automatic registration" but as a **suggestion**
(§1). Locale is never silently written over a saved user preference.

---

## 1. (a) One-click language suggestion on first slash use

### Method

When the user has no saved language preference and `interaction.locale`
(mapped to a supported language) differs from the resolved language, a one-off ephemeral suggestion is added **next to** the command's normal response:

> **Scenario A1 — user with a Turkish client, first `/balance` use**
> *(server default English, no user preference, `interaction.locale = "tr"`)*
>
> The bot gives the `/balance` response normally (in the current language). Below it, an ephemeral line visible only to the user:
>
> ```
> 💬 Bu sunucuda bot İngilizce konuşuyor. Türkçe mi konuşalım?
> [ Türkçe kullan ]  [ Hayır, böyle kalsın ]
> ```
>
> - `[Türkçe kullan]` → preference `tr`, source=`locale-prompt` is saved;
>   the ephemeral message is updated to "Tamam, bundan sonra Türkçe konuşacağım."
>   (message in the new language + one line in the old language, §4).
> - `[Hayır, böyle kalsın]` → `locale_prompt_dismissed` is marked; never
>   shown again. The user can always change it with `/language`.

### Advantages

- Zero setup friction: the user needs to know nothing,
  the client language is already known.
- The command response is not blocked; the suggestion is added asynchronously. If the user ignores it,
  their work is not disrupted.
- One click = low error probability; no typing (modal/input) needed.

### Risks and points of confusion

| Risk | Description | Prevention |
|---|---|---|
| `locale` ≠ language preference | The client language may differ from the language in which the user wants to talk to the bot (e.g. a user who uses Discord in English but is in a Turkish server; a shared account). | Instead of silently saving, request a **one-click confirmation**. The suggestion turns into a saved preference. |
| Repeated nagging | If the suggestion is shown on every command, the user will flee. | **Once** per user; no repeat after accept/reject. A persistent "reject" flag is needed (query: `locale_prompt_seen_at` in the user preference table). |
| Conflict with the server default | If the server admin chose Turkish as default and the user's client is English, showing an English suggestion while the bot answers in Turkish is meaningless. | The suggestion is shown only if `locale != resolved language` **and** there is no user preference; if the server default already matches the user's locale, no suggestion appears. |
| Unsupported locale | If Discord locales (`de`, `es-ES`, `pt-BR` …) are outside the supported language set, the suggestion becomes meaningless. | Show the suggestion only for locales mapping to supported languages; otherwise silently fall back to English. |
| Ephemeral + command conflict | If the command already responds ephemerally, a second ephemeral message must technically be sent separately (followup). | The suggestion is sent as a separate ephemeral followup after the command's own response has finished; the command flow is not held up. |
| Clicking in a public channel | Since the suggestion is ephemeral, nobody else can see or click it. Still, an ownership check is added following the `HelpPagesView` pattern. | `interaction_check`: only the caller of the command may click. |

### Recommendation

**Implement — but do not save silently, use one-click confirmation.** The "can be taken and saved automatically" possibility in the card title works, but a wrong record
locks the user into a bot in a language that is not theirs and creates chaos when the fix path
(`/language`) is not in the user's mind (§4). One-click confirmation
gives the same ease and removes the risk. Additional conditions:

1. Only on the first slash (or first few); once per user.
2. The command's actual response is given **first** and in full; the suggestion does not cut it off
   or delay it.
3. If rejected, never asked again. Accept, reject and display times are saved to the user
   preference (so the data is ready if a "ask again every 90 days" decision is wanted later).
4. Prefix commands have no locale; this method is valid only for slash.
   The prefix-only user is reached via the tour (§2) or `/language` (§3).
5. The suggestion text is bilingual: first line in the user's *suggested* language
   (top line in Turkish for a Turkish user), English counterpart below —
   so the user understands what they are clicking even on a wrong mapping.

---

## 2. (b) Language selection step inside `f.tur` / `/tur`

### Method

Because the tour is a guide the user opens **of their own accord**, it is the safest surface for language selection:
the user has come for help and is ready to answer questions.
But tour pages must be written in one language — which language we open the tour in is
the classic chicken-and-egg problem.

### Proposed flow (tour pattern, step proposal)

The tour's first screen becomes a **minimal bilingual gate**; the text is not translated,
two large buttons labelled with endonyms are placed:

> **Scenario B1 — user with no preference opens `/tur`**
>
> ```
> 👋 Kumiho'ya hoş geldin! Önce dilini seç / Pick your language:
>
> [ 🇹🇷 Türkçe ]   [ 🇬🇧 English ]
>
> (İstersen geçebilirsin — dili sonra /language ile değiştirebilirsin.
>  Skip for now — you can change it later with /language.)
> ```
>
> - The language of whoever clicks the button is saved (source=`tour`), the tour continues in the clicked language:
>   "Harika! Şimdi sana komutları gezdireyim…"
> - `[Geç / Skip]` → the tour continues in the default (resolved) language; no record
>   is made, never asked again (merged with the flag in §1).
> - If a user with a saved preference opens the tour, the gate screen is not shown;
>   the tour starts directly in their language. Optionally a small
>   "Dili değiştir: [Türkçe] [English]" line can be added at the end of the tour — not a mandatory step.

### Advantages

- The user already opens the tour with the intent "guide me"; the language question is
  congenial to them, not a surprise.
- Because button labels are endonyms (`Türkçe`, `English`) they **need no translation in any language** — everyone recognises their own language name.
- If the tour later becomes part of the new-user (onboarding) flow, language selection
  becomes the natural first step; and it has been asked anyway.

### Risks

| Risk | Description | Prevention |
|---|---|---|
| Language cannot be asked before the tour opens | A user who never visits the tour cannot be reached. | The tour is not the only channel: §1 (slash suggestion) and §3 (`/language`) run in parallel. The tour is the third contact point. |
| Feeling of a mandatory step | A blocking language question at the start of the tour lengthens a short tour. | The `[Geç]` button is on the same row, same size; once skipped, never asked again. |
| Supported language count grows | More than 2 languages do not fit on a button row. | tr/en assumed at the start; if the language count exceeds 5, switch to the select pattern in §3 (the same button set was designed there). |
| Bilingual text maintenance | The gate screen text is written by hand in two languages. | Fixed single-screen text; at the translation-JSON migration stage it is carried over as the `welcome.pick_language` key. |

### Recommendation

**Implement — as a tour gate, not for those with a saved preference, with `Skip`.**
Design the tour card (GRUP-6G) so it can incorporate this in a next step:
an optional `language_gate=True` parameter on the tour view; the view shows the gate
screen only if `user_pref is None`. No code implementing §2 of this document is written before the tour card goes into use (dependency).

---

## 3. (c) `/language` command — button design

### Method

A single permanent, easy-to-find, always-working command. Presented in slash + prefix double
form (`/language`, `f.language`); the command name is English as the capital requires
(not the only permanent exception compatible with the migration of existing Turkish slash names to English, but the first example of the rule).

### Design

> **Scenario C1 — user calls `/language`** *(ephemeral, only the caller sees it)*
>
> ```
> 🌐 Dilin / Your language
> Şu an: Türkçe (tercihin) · Sunucu varsayılanı: İngilizce
>
> [ 🇹🇷 Türkçe ✅ ]  [ 🇬🇧 English ]  [ Sıfırla / Reset ]
> ```
>
> - The current-language button is marked `✅` and **disabled** (not clicked again).
> - `[Sıfırla / Reset]` deletes the user preference; resolution falls back to the server
>   default (or English if none). It is stated explicitly in the text:
>   "Tercihin silindi; artık bu sunucunun varsayılanı geçerli."
> - When a choice is made, the ephemeral message is updated in the new language; a one-line confirmation in the
>   old language is added to the first line (bilingualism during the §4 transition period).
> - At 120 s `on_timeout` → buttons are disabled (pattern: `main.py:241-246`,
>   difference: here the message is not deleted, only disabled; the user
>   can call `/language` again).

**Button or select?** If the supported language count is ≤ 5, a **button row**,
otherwise a select menu. Since the starting set is tr+en (2 languages), the buttons are
visible on every use and the click count is one. The switch to the select pattern
can be made with a Turkish placeholder ("Dil seç…"); this is noted in the design now.

**No selection by typing.** The user is not asked to type `tr` / `en` —
misspelling (`turkce`, `turkish`) is a second error surface. Because the buttons are
labelled with endonyms, even someone who cannot read the language finds their own language name.

### Server default (admin side)

The 2nd link of the chain requires an admin command; the administrator version of the same view:

```
> **Scenario C2 — admin calls `/language`, clicks the "sunucu varsayılanı" row**
>
> [Bu sunucunun varsayılanı: 🇬🇧 English]  [değiştir]
> ```
>
- Visible only with the `manage_guild` permission; for an unauthorised user the row is never
  shown (everyone can use `/language` — their own preference
  is private to them).
- The change happens **with a confirmation step**: "Bu sunucuda tercihi olmayan herkes
  Türkçe görecek. Emin misin?" `[Evet, Türkçe yap]` `[Vazgeç]`
  (pattern: `ModConfirmView`, `moderation.py:1429`).
- To avoid a permanent panel, an ephemeral view opened and closed by calling the command
  suffices; the server setting is permanently recorded.

### Risks

| Risk | Prevention |
|---|---|
| Someone clicks the button and changes someone else's language | Ephemeral view + `interaction_check` ownership (`main.py:150-157` pattern). |
| `/language` is unknown | Unknownness is solved not from error messages but from the §1 and §2 contact points. Additionally, a `/language — dili değiştir` hint in the footer of every bot response in the wrong language (§4). |
| Not found if the command name is searched in Turkish | The Turkish *description* is visible in slash autocomplete (§5); the command name stays English but the description teaches the language. On the prefix side, a typo suggestion ("bunu mu demek istediniz: `f.language`") does the same job. |
| Global slash slot (+1) | `/language` counts towards the 100 global limit. The prefix form (`f.language`) spends no slot; worth it for slash discoverability. The slot budget is counted in FINAL-4 together with the other I18N/slash cards. |

### Recommendation

**Implement — as the single canonical language-change surface.** All suggestion flows
(§1, §2) ultimately connect here; the "change language" hint everywhere
shows the `/language` name. The server default is managed from the authorised row of the same command.

---

## 4. (d) Easy change on a wrong selection

### Basic principle

A wrong language selection is not fatal and the user locking themselves out
must be **impossible**. There are three technical pillars to this:

1. The `/language` command name is the same in every language (English) — the user can call the command by rote even in the wrong
   language.
2. Language buttons carry endonym labels — even a user who cannot read their language
   finds their own language name (e.g. if the bot mistakenly speaks German, the
   `Türkçe` button still says "Türkçe").
3. Slash autocomplete descriptions can be localised into the user's *Discord client* language
   (§5) — they work independently of the bot language.

### Flow

> **Scenario D1 — user mistakenly selects English (Turkish client)**
>
> 1. The `/language` confirmation comes bilingually:
>    ```
>    ✅ Language set to English.
>    ✅ Dil İngilizce olarak ayarlandı. Değiştirmek için /language yaz.
>    ```
>    The user reads the Turkish line and notices the mistake at once.
> 2. A one-click undo button sits in the confirmation message:
>    `[↩️ Önceki dile dön / Switch back]` — valid for 120 s.
> 3. If missed, in the footer of the next first bot response / ephemeral footnote:
>    `— dili değiştirmek için /language` hint (not a permanent footer,
>    in the first one or two responses after a wrong selection; an endless hint would be noise).

Additional rules:

- **The change command is always open, without cooldown.** The user can try back-to-back;
  the bot does not resist. (Small anti-spam note: since only ephemeral
  responses are produced, there is no channel pollution.)
- **The Reset option** (§3) gives the user an exit "delete the preference, return to the server's"
  — this is the shortest way out of a wrong selection. The original text: "tercihi sil, sunucudakine dön"
- **No silent locale recording** (§1): a wrong record is already blocked by the confirmation step;
  the only wrong-record path that cannot be blocked is the tour gate, where
  `[Geç]` and the bilingual confirmation provide the same protection.
- At the moment of the language switch, bot responses stay **bilingual for a while**:
  in the confirmation message and the first help/summary response, old+new language one below the other.
  This prevents the feeling that "the bot broke".

### Confusion risks

| Risk | Prevention |
|---|---|
| The user does not notice they changed language (response language changes but they do not understand what happened) | Every change is announced with a high-visibility ephemeral confirmation; the confirmation is bilingual. |
| A user stuck in the wrong language does not know `/language` | The way to change language is taught in `/help` and the tour (§5); even in the wrong language the `/language` name does not change. |
| Someone else changes the language on a shared account | The preference is bound to the user account; the victim returns to the old state in two clicks with `/language` + `[Sıfırla]`. |

---

## 5. (e) Teaching the English command name to the Turkish user

### Problem

According to the capital, `/balance` will forever stay `/balance`; a Turkish user tends to
type `bakiye` into the communication box. The teaching burden is not on the command **name**,
but on the three surfaces where the user *sees* the command:

1. **Slash autocomplete** (Discord client): the command name looks English but
   thanks to `description_localizations` its description looks in the user's language.
   When the user types `/` then `ba`, they see the `/balance` + "Bakiyeni gösterir"
   line — the name sticks.
2. **Help** (`MyHelp` / `/tur`): every command is listed in two forms and with a Turkish description.
   The existing pattern is ready for this: e.g. the usage
   lines in `Commands/forums.py` already show the `{prefix}forum olustur <isim> • /forum olustur isim:<ad>` pair
   (when the names become English, the same pair continues with English names).
3. **Typo suggestion**: to a user typing `f.bakiye` in prefix,
   "bunu mu demek istediniz: `f.balance`" — the existing fuzzy suggestion pattern
   (UX-A scope) also serves language teaching.

### Example teaching table (form to be used in tour / help)

| Turkish intent | English command | Form as it will appear in help |
|---|---|---|
| What's my balance? | `f.balance` · `/balance` | "`balance` — Bakiyeni ve sıralamanı gösterir" |
| Get the daily reward | `f.daily` · `/daily` | "`daily` — Her gün ücretsiz para al" |
| What's my rank? | `f.rank` · `/rank` | "`rank` — Seviye ve XP kartın" |
| Who are the best? | `f.leaderboard` · `/leaderboard` | "`leaderboard` — Sunucu sıralaması" |
| Is the bot working? | `f.ping` · `/ping` | "`ping` — Botun yanıt hızını ölçer" |
| Change my language | `f.language` · `/language` | "`language` — Botun dilini seç" |

(The names are existing English commands in the code; the table is an example of the teaching form,
extracting a command inventory is not in this card's scope.)

### Rule proposals

- **No Turkish alias is added.** A `bakiye` → `balance` alias looks practical,
  but violates the capital (the command name becomes bilingual), and creates alias
  maintenance and autocomplete pollution on every command. Teaching is done from descriptions;
  an alias is only discussed separately if user testing proves autocomplete insufficient.
- **Description localisation becomes a required field:** a new slash command
  is not accepted without at least tr+en in `description_localizations`
  (P2-8 finding closure condition). The Turkish description in autocomplete is
  the main tool for teaching the English name.
- **Tour examples go paired:** in the tour every command is introduced with a "Türkçe gloss + İngilizce ad" pair
  (continuation of the B1 flow in §2). Example: "`f.balance` yaz,
  bakiyeni görürsün."
- **Parameter names also stay English** (no `kullanici:` instead of `user:`);
  parameter descriptions are localised — autocomplete explains the parameter to the user in Turkish but leaves the name in English.
- If the user types `f.bakiye` on the prefix side, the fuzzy suggestion replies
  "`f.balance` mı demek istediniz?" — this message is also in the user's language.
  The user returns from their mistake by learning the command name; this is not an error, it is a teaching moment.

### Risks

| Risk | Prevention |
|---|---|
| The user never learns the English name and leaves the bot | Autocomplete + help + fuzzy suggestion trio; none requires memorising names, all are "choosing by seeing". |
| Client language English but user wants Turkish | `description_localizations` follows the client language; an English-client user who wants Turkish sees descriptions in English — but the response language becomes Turkish via `/language`. A small inconsistency, acceptable; the main channel is the bot response. |
| Mixed TR/EN history (`/komut-kapat` era) | While migration cards convert names to English, help texts are updated at the same time; a transition note to the user, "komutlar yenilendi, adlar artık İngilizce ama açıklamalar Türkçe", is given in `/tur` and help. |

---

## 6. Method comparison summary

| Method | Contact moment | Friction | Wrong-selection risk | Antidote to the risk |
|---|---|---|---|---|
| (a) Locale suggestion | First slash | Very low (one click) | Medium (locale ≠ preference) | Confirmation step; no silent recording |
| (b) Tour gate | `/tur` opening | Low (`Skip` exists) | Low | Bilingual gate + right to skip |
| (c) `/language` buttons | User request | Low (single command) | Low | Endonym buttons + Reset |
| (d) Undo chain | Moment of change | Very low | — | Bilingual confirmation + undo button |
| (e) Name teaching | Continuous (autocomplete/help) | None | None | Description localisation |

None alone is sufficient; the three contact points (a/b/c) complement each other,
(d) is the safety belt of all of them, (e) solves command-name unknownness in the long term.

---

## 7. Recommended flow (synthesis)

1. **Resolution:** user preference > server default > if unknown,
   English. In slash, `interaction.locale` is kept only as a *candidate* if it maps to a supported language.
2. **At first slash contact** (§1): after the command response is given,
   a one-click ephemeral language suggestion to the user without a preference. Accept = record
   (source=`locale-prompt`), reject = never ask again.
3. **In the tour** (§2): a bilingual gate for those without a preference; choice or `Skip`.
   No gate is shown to those with a preference.
4. **Canonical path** (§3): `/language` (and `f.language`) always buttoned,
   ephemeral, ownership-protected; inside it *change your own language* +
   *reset* + (if authorised) *change the server default* options.
5. **Change safety** (§4): every change gets a bilingual confirmation +
   undo button; `/language` has no cooldown; even in the wrong language the command name
   and button endonyms do not change.
6. **Teaching** (§5): all slash descriptions with `description_localizations`
   tr+en; help and tour show every command with a Turkish gloss + English name pair;
   the prefix typo suggestion speaks the same language.
7. **Record model (note to the implementation card):** the user preference is a single row —
   `user_id, lang, source, locale_prompt_seen_at, updated_at`;
   the server default is a `default_lang` column in the guild settings. This document
   does not design a schema; fields are listed only to the extent the flows need them
   (the flags come from §1/§2's "never ask again" condition).

### Open questions for the owner

1. Is the starting language set only **tr+en**? (Button design in §3 is based on this;
   if the set grows, a switch to the select pattern is needed.)
2. When the locale suggestion is on, should it still save automatically, or the **one-click confirmation** in §1?
   (Proposal: confirmation.)
3. Should a rejected locale suggestion never be asked again, or once after e.g. 90 days?
   (Proposal: never; `/language` is always at the door.)
4. Should the server-default admin screen fall within this card or the setup panel card?
   (Proposal: the `/language` row in this card, panel integration in the setup card.)

---

## 8. Verification notes

- This document is a doc-only research piece; no product code, schema or tests were run.
- Sources: `main.py:70-246` (HelpPagesView pattern),
  `docs/slash-migration/SUPERVISOR.md` P2-8 (no locale infrastructure),
  `Commands/administration/moderation.py:1429` (confirmation view pattern),
  `Commands/forums.py` usage lines (dual-form display pattern),
  existing English command names (`Commands/economy.py:582,754,2341`,
  `Commands/leveling.py:753`, `Commands/utils.py` slash names).
- The `f.tur` reference is based on the GRUP-6G plan; `Commands/onboarding.py`
  does not yet exist on this base (§0 dependency note).
