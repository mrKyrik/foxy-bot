# EMU-P4 Report — English Admin, Zero Prior Knowledge (Live Emulator Run)

Persona: `p4`, locale `en`. Session: `emu-8` on the live emulator at `http://127.0.0.1:8799`.

**Starting knowledge (as briefed):** I am in a Discord server with a bot. Someone told me
`f.help` and `f.tur` exist. That is all I know. I read no source code; every command below
after those two was discovered from what the bot itself showed me in STATE (help pages,
the tour, error text, buttons).

**Actions taken:** 31 (messages + buttons + selects). Requirement was ≥12.

**How to read this report:** each scenario gives my result, the exact sticking point
(quoted from the bot), and a verdict on whether it works with zero prior knowledge.
My step-by-step reasoning is included in the "What I did and why" lines — those are the
decisions I actually made from STATE, in order.

---

## G12 — Change my language (EN): ✅ Completed

**What I did and why**

1. `f.help` — the only command I know. It opened "❓ Interactive Help Center ❓" in English,
   with a category select and Prev/Next buttons (all disabled on page 1/1).
2. Selected Management & Settings from the category select (values are Turkish keys,
   labels are English — see friction note). The help message edited in place to
   "⚙️ Management & Settings ⚙️", page 1/2. No language command there.
3. Pressed `help:next` (now enabled) → page 2/2, which lists:
   "`f.[language|dil] ` = Open the language panel (ephemeral)."
4. `f.language` → "🌐 Your language — Currently: **English** (your preference) ·
   Server default: **English**", with buttons `Türkçe`, `English ✅` [disabled], `Reset`.
   The disabled English button told me English was already my setting, so to *test* a
   switch I picked Turkish.
5. `lang_tr` → panel flipped to Turkish: "🌐 Dilin — Şu an: **Türkçe** (tercihin) ·
   Sunucu varsayılanı: **English**", confirmation "✅ Dil Türkçe olarak ayarlandı." plus a
   second line "✅ Language set to English." Buttons flipped (Turkish now disabled/green,
   English enabled), and a new `↩️ Önceki dile dön` (undo) button appeared.
6. `lang_en` → panel back in English: "Currently: **English** (your preference)",
   "✅ Language set to English." — but the stale opposite line "✅ Dil Türkçe olarak
   ayarlandı." still sat underneath it.

**Sticking points (quoted)**

- Finding the command took 3 steps through help pagination; there is no language control
  on the help home page itself.
- After switching back to English, the panel showed both confirmations at once:
  "✅ Language set to English." followed by "✅ Dil Türkçe olarak ayarlandı."
  As an English reader I could tell which was current only from the "Currently:" line
  and the disabled button.
- Category select values are Turkish (`Yönetim ve Ayarlar`) under English labels
  (`Management & Settings`) — invisible in Discord UI, but an odd seam.

**Works with zero knowledge? Yes.** Help → Management & Settings page 2 names
`f.language` in plain English; the panel states the current language and server default,
disables the already-active choice, and confirms each switch bilingually. I never needed
anything I wasn't shown.

**Result: Completed.**

---

## G1 — Finish the tour from the start: ✅ Completed (with workarounds)

**What I did and why**

1. `f.tur` (known) → "🧭 Welcome to Kumiho — Quick Tour", six category buttons
   (General, Fun, Economy, Leveling, Tickets, Moderation). The intro promised:
   "you can return anytime with **↩️ Categories**".
2. `tur:category:genel` → General page with `Try Example`, `Next`, `Categories` buttons.
3. `tur:try` → "▶️ Try Example: 🔧 General" with a live `/ping` preview (42 ms).
   **This view had no buttons at all** — no Next, no back. I was stranded.
4. Recovery: I re-typed `f.tur` (the other command I know) and started over.
5. `tur:category:eglence` → Fun page. `tur:next` → Economy. ✓ advanced.
6. `tur:next` five more times → **stayed on Economy every time.** Next was looping.
7. `tur:back` → categories. `tur:category:seviye` → Leveling. `tur:next` → Tickets. ✓
8. `tur:next` again → **stayed on Tickets.** Looping again.
9. `tur:back`, then `tur:category:moderasyon` → Moderation page, where Next was
   relabelled "Finish Tour". `tur:next` → "🎉 Tour complete! — You've seen every
   category. Now type `/` and try the commands yourself; if you get stuck, check `f.help`."

**Sticking points (quoted)**

- Try Example dead-end: after pressing it, the panel showed "This preview is only
  visible to you • Kumiho Tour" and *no* navigation buttons. The intro's promise
  "you can return anytime with ↩️ Categories" was not true on that screen; only
  re-running `f.tur` got me out.
- `Next` loops in place on some categories: from Economy it re-rendered Economy
  5× in a row; from Tickets it re-rendered Tickets. It advanced correctly from
  Fun → Economy and Leveling → Tickets. A zero-knowledge user pressing Next has
  no signal anything is wrong — the same page just reappears.
- The tour finished only because I bypassed Next by jumping category-to-category
  via Categories, then used the final "Finish Tour" button.

**Works with zero knowledge? Mostly — the happy path works, the guided path doesn't.**
Starting the tour and reading categories works immediately in English. But the two
navigation aids the tour advertises (Try Example → back, and Next) both break:
Try Example strands you, Next silently loops on Economy/Tickets. A complete beginner
would likely conclude the tour is broken at Economy and never see "Tour complete!".

**Result: Completed** (tour finished, all six categories seen) — **flagged: Next loops
on Economy and Tickets; Try Example has no way back.**

---

## Y4 — Unauthorized member opens the moderation panel: ✅ Completed

**What I did and why**

1. The tour's Moderation page (seen during G1) named `f.modpanel` = "Button moderation
   panel (permission required)" — that's where I learned the command.
2. `f.modpanel` → denied immediately:
   "❌ Permission denied — To use this command you need the following permission(s):
   `Timeout Members`. This permission usually belongs to a role — if you think you
   should have it, ask a server administrator. Type `f.help modpanel` for correct usage."
   plus a ❓ Help button.
3. Pressed the Help button → usage reminder only ("Example usage: `f.modpanel`",
   "Type `f.help` for the full command list."). It did not repeat the permission guidance.
4. Followed the error's own instruction: `f.help modpanel` → "🔨 modpanel 🔨 — Opens the
   button moderator control panel", syntax `f.[modpanel|mod_panel]`. The detail page
   does **not** mention the Timeout Members requirement.

**Sticking points (quoted)**

- The error itself is exemplary: it names the exact permission, explains it belongs to
  a role, and tells me to ask a server administrator. Nothing to fix there.
- Minor: the two follow-up surfaces the error points to (Help button, `f.help modpanel`)
  drop the permission information — a user who lands there first might retry and loop
  into the same denial without learning why.

**Works with zero knowledge? Yes.** An unauthorized user gets one clear English message
that says what is missing and who can fix it. This is the model the other errors should
follow.

**Result: Completed.**

---

## S2 — Commands from DM (tour, ping, daily): ✅ Completed

**What I did and why**

1. `f.tur` with `channel_id="dm"` → the full tour opened in DM, in English, no errors.
   Clicked `tur:category:genel` in DM → General page rendered in DM; button context
   (DM vs guild) was preserved.
2. `f.ping` in DM → "🏓 Pong! — Latency: **42ms**". Clean.
   (I knew `f.ping` because the guild tour's General page listed `/ping`.)
3. `f.daily` in DM (from the tour's Economy page listing `/daily`) → **two** embeds:
   - "❌ Server Required — Economy commands can only be used in a server channel."
   - "❌ Action could not be performed — You cannot use this command right now; a
     required condition was not met. Check your permissions and the command's usage
     conditions. Type `f.help daily` for correct usage." with a ❓ Help button.

**Sticking points (quoted)**

- DM `f.daily` produces a *double* error: the first embed is precise and correct
  ("Economy commands can only be used in a server channel"), the second is generic
  and misleading ("Check your permissions") — in DM my problem is not permissions.
  Two error cards for one mistake reads as spam (compare the README's warning that
  DM help responses can print many "Server Required" errors; here it is exactly 2).
- Everything else in DM (tour incl. buttons, ping) worked with no guild-only errors.

**Works with zero knowledge? Yes for tour/ping; partially for daily.** A DM user can
take the tour and ping normally. For economy commands the first message tells the
truth clearly; the appended generic error dilutes it.

**Result: Completed** (all three DM commands attempted; daily correctly refused in DM)
— **flagged: double error embed for DM `f.daily`, second one misdirects to permissions.**

---

## Summary

| Scenario | Result | Zero-knowledge verdict |
|---|---|---|
| G12 language change | ✅ Completed | Works. Found via help p.2; panel confirms both directions bilingually. Minor: stale opposite-language confirmation line after switching back. |
| G1 tour | ✅ Completed (workarounds) | Starts fine, but `Next` loops in place on Economy (5×) and Tickets (1×), and Try Example strands you with no back button. Finished only by category-jumping via Categories. |
| Y4 permission error | ✅ Completed | Works exemplarily: names `Timeout Members`, says ask a server administrator. Minor: Help button / `f.help modpanel` drop the permission info. |
| S2 DM commands | ✅ Completed | Tour + ping clean in DM (buttons keep DM context). `f.daily` double-errors: precise "Server Required" + generic misleading "check your permissions" embed. |

**Overall:** an English admin with zero prior knowledge can complete all four scenarios
using only `f.help` / `f.tur` and what the bot shows. The two real defects found are in
the tour's navigation (Next loops; Try Example dead-end) and the redundant second error
embed for DM economy commands. Language surfaces are consistently English and actionable.

---

## APPENDIX — Session transcript (emu-8, persona p4, locale en)

```markdown
# Emulator transcript — emu-8

- Persona: `p4` (p4)
- Dil: `en`
- Sunucu: Example Community

## Turlar

- **2026-12-13T12:00:01+00:00** `session acildi` -> persona=p4 locale=en
- **2026-12-13T12:00:05+00:00** `message @ 2026-12-13T12:00:02+00:00` -> bot: ❓ Interactive Help Center ❓
- **2026-12-13T12:00:07+00:00** `select @ 2026-12-13T12:00:06+00:00` -> mesaj guncellendi: ⚙️ Management & Settings ⚙️
- **2026-12-13T12:00:09+00:00** `button @ 2026-12-13T12:00:08+00:00` -> mesaj guncellendi: ⚙️ Management & Settings ⚙️
- **2026-12-13T12:00:13+00:00** `message @ 2026-12-13T12:00:10+00:00` -> komut calisti; bot: 🌐 Your language
- **2026-12-13T12:00:15+00:00** `button @ 2026-12-13T12:00:14+00:00` -> mesaj guncellendi: 🌐 Dilin
- **2026-12-13T12:00:17+00:00** `button @ 2026-12-13T12:00:16+00:00` -> mesaj guncellendi: 🌐 Your language
- **2026-12-13T12:00:21+00:00** `message @ 2026-12-13T12:00:18+00:00` -> komut calisti; bot: 🧭 Welcome to Kumiho — Quick Tour
- **2026-12-13T12:00:24+00:00** `button @ 2026-12-13T12:00:22+00:00` -> bot: 🔧 General Commands🔧
- **2026-12-13T12:00:27+00:00** `button @ 2026-12-13T12:00:25+00:00` -> bot: ▶️ Try Example: 🔧 General
- **2026-12-13T12:00:31+00:00** `message @ 2026-12-13T12:00:28+00:00` -> komut calisti; bot: 🧭 Welcome to Kumiho — Quick Tour
- **2026-12-13T12:00:34+00:00** `button @ 2026-12-13T12:00:32+00:00` -> bot: 🎮 Fun Commands🎮
- **2026-12-13T12:00:37+00:00** `button @ 2026-12-13T12:00:35+00:00` -> bot: 💰 Economy Commands💰; mesaj guncellendi: 🎮 Fun Commands🎮
- **2026-12-13T12:00:40+00:00** `button @ 2026-12-13T12:00:38+00:00` -> bot: 💰 Economy Commands💰; mesaj guncellendi: 💰 Economy Commands💰
- **2026-12-13T12:00:43+00:00** `button @ 2026-12-13T12:00:41+00:00` -> bot: 💰 Economy Commands💰; mesaj guncellendi: 💰 Economy Commands💰
- **2026-12-13T12:00:46+00:00** `button @ 2026-12-13T12:00:44+00:00` -> bot: 💰 Economy Commands💰; mesaj guncellendi: 💰 Economy Commands💰
- **2026-12-13T12:00:49+00:00** `button @ 2026-12-13T12:00:47+00:00` -> bot: 💰 Economy Commands💰; mesaj guncellendi: 💰 Economy Commands💰
- **2026-12-13T12:00:52+00:00** `button @ 2026-12-13T12:00:50+00:00` -> bot: 💰 Economy Commands💰; mesaj guncellendi: 💰 Economy Commands💰
- **2026-12-13T12:00:55+00:00** `button @ 2026-12-13T12:00:53+00:00` -> bot: 🧭 Welcome to Kumiho — Quick Tour; mesaj guncellendi: 💰 Economy Commands💰
- **2026-12-13T12:00:58+00:00** `button @ 2026-12-13T12:00:56+00:00` -> bot: 📈 Leveling Commands📈
- **2026-12-13T12:01:01+00:00** `button @ 2026-12-13T12:00:59+00:00` -> bot: 🎫 Tickets Commands🎫; mesaj guncellendi: 📈 Leveling Commands📈
- **2026-12-13T12:01:04+00:00** `button @ 2026-12-13T12:01:02+00:00` -> bot: 🎫 Tickets Commands🎫; mesaj guncellendi: 🎫 Tickets Commands🎫
- **2026-12-13T12:01:07+00:00** `button @ 2026-12-13T12:01:05+00:00` -> bot: 🧭 Welcome to Kumiho — Quick Tour; mesaj guncellendi: 🎫 Tickets Commands🎫
- **2026-12-13T12:01:10+00:00** `button @ 2026-12-13T12:01:08+00:00` -> bot: 🛡️ Moderation Commands🛡️
- **2026-12-13T12:01:13+00:00** `button @ 2026-12-13T12:01:11+00:00` -> bot: 🎉 Tour complete!; mesaj guncellendi: 🛡️ Moderation Commands🛡️
- **2026-12-13T12:01:17+00:00** `message @ 2026-12-13T12:01:14+00:00` -> bot: ❌ Permission denied
- **2026-12-13T12:01:20+00:00** `button @ 2026-12-13T12:01:18+00:00` -> bot: **Example usage:** `f.modpanel`

Type `f.help modpanel` for correct usage.

Type
- **2026-12-13T12:01:24+00:00** `message @ 2026-12-13T12:01:21+00:00` -> bot: 🔨 modpanel 🔨
- **2026-12-13T12:01:28+00:00** `message kanal=dm @ 2026-12-13T12:01:25+00:00` -> komut calisti; bot: 🧭 Welcome to Kumiho — Quick Tour
- **2026-12-13T12:01:31+00:00** `button @ 2026-12-13T12:01:29+00:00` -> bot: 🔧 General Commands🔧
- **2026-12-13T12:01:35+00:00** `message kanal=dm @ 2026-12-13T12:01:32+00:00` -> komut calisti; bot: 🏓 Pong!
- **2026-12-13T12:01:40+00:00** `message kanal=dm @ 2026-12-13T12:01:36+00:00` -> bot: ❌ Server Required; bot: ❌ Action could not be performed (DM kontrol hatasi: CheckFailure)

## Mesajlar

- `2026-12-13T12:00:03+00:00` **p4**: f.help
- `2026-12-13T12:00:04+00:00` **Kumiho (bot)**: ⚙️ Management & Settings ⚙️
- `2026-12-13T12:00:11+00:00` **p4**: f.language
- `2026-12-13T12:00:12+00:00` **Kumiho (bot)**: 🌐 Your language
- `2026-12-13T12:00:19+00:00` **p4**: f.tur
- `2026-12-13T12:00:20+00:00` **Kumiho (bot)**: 🧭 Welcome to Kumiho — Quick Tour
- `2026-12-13T12:00:23+00:00` **Kumiho (bot)**: 🔧 General Commands🔧
- `2026-12-13T12:00:26+00:00` **Kumiho (bot)**: ▶️ Try Example: 🔧 General
- `2026-12-13T12:00:29+00:00` **p4**: f.tur
- `2026-12-13T12:00:30+00:00` **Kumiho (bot)**: 🧭 Welcome to Kumiho — Quick Tour
- `2026-12-13T12:00:33+00:00` **Kumiho (bot)**: 🎮 Fun Commands🎮
- `2026-12-13T12:00:36+00:00` **Kumiho (bot)**: 💰 Economy Commands💰
- `2026-12-13T12:00:39+00:00` **Kumiho (bot)**: 💰 Economy Commands💰
- `2026-12-13T12:00:42+00:00` **Kumiho (bot)**: 💰 Economy Commands💰
- `2026-12-13T12:00:45+00:00` **Kumiho (bot)**: 💰 Economy Commands💰
- `2026-12-13T12:00:48+00:00` **Kumiho (bot)**: 💰 Economy Commands💰
- `2026-12-13T12:00:51+00:00` **Kumiho (bot)**: 💰 Economy Commands💰
- `2026-12-13T12:00:54+00:00` **Kumiho (bot)**: 🧭 Welcome to Kumiho — Quick Tour
- `2026-12-13T12:00:57+00:00` **Kumiho (bot)**: 📈 Leveling Commands📈
- `2026-12-13T12:01:00+00:00` **Kumiho (bot)**: 🎫 Tickets Commands🎫
- `2026-12-13T12:01:03+00:00` **Kumiho (bot)**: 🎫 Tickets Commands🎫
- `2026-12-13T12:01:06+00:00` **Kumiho (bot)**: 🧭 Welcome to Kumiho — Quick Tour
- `2026-12-13T12:01:09+00:00` **Kumiho (bot)**: 🛡️ Moderation Commands🛡️
- `2026-12-13T12:01:12+00:00` **Kumiho (bot)**: 🎉 Tour complete!
- `2026-12-13T12:01:15+00:00` **p4**: f.modpanel
- `2026-12-13T12:01:16+00:00` **Kumiho (bot)**: ❌ Permission denied
- `2026-12-13T12:01:19+00:00` **Kumiho (bot)**: **Example usage:** `f.modpanel`

Type `f.help modpanel` for correct usage.

Type `f.help` for the full command list.
- `2026-12-13T12:01:22+00:00` **p4**: f.help modpanel
- `2026-12-13T12:01:23+00:00` **Kumiho (bot)**: 🔨 modpanel 🔨
- `2026-12-13T12:01:26+00:00` **p4**: f.tur
- `2026-12-13T12:01:27+00:00` **Kumiho (bot)**: 🧭 Welcome to Kumiho — Quick Tour
- `2026-12-13T12:01:30+00:00` **Kumiho (bot)**: 🔧 General Commands🔧
- `2026-12-13T12:01:33+00:00` **p4**: f.ping
- `2026-12-13T12:01:34+00:00` **Kumiho (bot)**: 🏓 Pong!
- `2026-12-13T12:01:37+00:00` **p4**: f.daily
- `2026-12-13T12:01:38+00:00` **Kumiho (bot)**: ❌ Server Required
- `2026-12-13T12:01:39+00:00` **Kumiho (bot)**: ❌ Action could not be performed
```
