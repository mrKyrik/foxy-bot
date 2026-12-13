# EMU-P4 Report — English Admin (zero knowledge, live emulator)

- Persona: `p4`, locale `en`, session: `emu-3`, server: `http://127.0.0.1:8799`
- Starting knowledge (by role): only that it is a Discord bot and that the `f.help` / `f.tur` commands exist. No source code was read; only emulator STATE outputs were used.
- Total actions: **17** (message + button + select). The ≥12 condition was met.
- Flow: `git merge main` was done (STATE.md conflict preserving both sides, merge commit `a914f9e`). The `emu/README.md` + `client.py` protocol was read (from the EMU-PROTOCOL branch, since it had not yet been merged to main); the client was taken to scratch and run, and no code entered the repo.

## Think-aloud diary (summary)

- THINK-0/1: "I don't know the bot at all... I'll see what's on screen." The session opened on a blank screen; a hint note told me to try `f.help, f.tur, f.ping, f.modpanel`. I typed `f.help` first.
- THINK-2/3: Help opened in English. For setup/language settings I chose the `Management & Settings` category, and when no language command was visible on the page I moved to page 2 with Next.
- THINK-4: On page 2 I saw the `f.[language|dil]` line; for P4-1 I typed it as-is.
- THINK-5/6: For the P4-2 setup I did not guess the command name; using help's own hint I queried `f.help setup` and ran the returned `f.setup` command.
- THINK-7/8: Setup gave `Permission denied`. I tried the Help button on the error (it only gave a usage example), then looked for a way through the tour with `f.tur`.
- THINK-9..11: For P4-5 I opened the `f.log` panel I had seen in help; both the Moderation Log selection and the Quick Setup button also demanded permission.
- THINK-12: For P4-6 I tried the `f.modpanel` from the hint; again a permission error.
- THINK-13/14: Instead of the admin write panels blocked by the permission wall, I reached P4-7 leveling from the read surfaces via the Leveling button in the tour; I opened the Try Example example.
- THINK-15: For P4-4 I deliberately typed the wrong command `f.asdfqwerxyz`.
- THINK-16/17: As a last attempt I reopened the tour and checked whether there was a setup explanation in the General category; there was none (ping/about/avatar/userinfo/owners).

## Task results

### P4-1 Verify language via /language — Completed

`f.help` → Management & Settings page 2 → the `f.language` panel opened. Visible text (quote):

> 🌐 Your language — "Currently: **English** (your preference) · Server default: **English**" / "Pick a language or reset yours." The English button `English ✅` is disabled (already selected).

- Sticking point: None. Slight ambiguity: the panel shows personal preference and server default on the same screen; since both were English, the criterion was met with "confirmed already English".
- Would it work with 0 knowledge? **Yes.** The path was found entirely from the help pages.

### P4-2 Complete the full setup in English — Failed (attempted)

`f.help setup` → `f.setup` was run, the panel never opened. Quote:

> ❌ Permission denied — "To use this command you need the following permission(s): `Administrator`. This permission usually belongs to a role — if you think you should have it, ask a server administrator. Type `f.help setup` for correct usage."

The Help button on the error only returned "**Example usage:** `f.setup`"; there was also no setup category in the tour (`f.tur` categories: General/Fun/Economy/Leveling/Tickets/Moderation), and no setup explanation appeared under General.

- Sticking point: the `f.setup` permission error blocked the panel completely; the setup steps were never seen in this session (so "is every step in English" could not be verified — the error text itself was in English).
- Would it work with 0 knowledge? **No.** The command was found with `f.help setup` but the permission wall could not be passed; it was not possible for the zero-knowledge admin persona to complete setup in this emulator.

### P4-3 Find help in English — Completed

`f.help` home page and the `Management & Settings` category list (2 pages) opened with entirely English labels: "❓ Interactive Help Center ❓", "Select a category to view commands...", "⬅️ Prev / ➡️ Next", the command descriptions were in English.

- Sticking point: None (apparently). Note: the select options' underlying values are Turkish (`Yönetim ve Ayarlar`, etc.) but the labels shown to the user in Discord are in English; also, server channel/role names (`#genel`, `Moderatör`) are server data, not bot text.
- Would it work with 0 knowledge? **Yes.** It was reached directly with the single known command `f.help`.

### P4-4 Error message language — Completed

Both errors were fully in English and pointed to a corrective next step. Quotes:

- On an unknown command: "❌ Command not found — The command you are looking for was not found. Check your spelling and try again. Type `f.help` for correct usage."
- On a permission error: "if you think you should have it, ask a server administrator. Type `f.help modpanel` for correct usage." + ❓ Help button.

- Sticking point: None; the error was not a dead end, there was guidance.
- Would it work with 0 knowledge? **Yes** (typing a wrong command was enough; the permission errors also came up on their own).

### P4-5 Set up the log channel in English — Partial

`f.log` panel opened in English ("📝 Log System Setup", Quick Setup / Detailed Settings, toggle options Message/Voice/Moderation... log). However both the Moderation Log selection and the Quick Setup button gave the same message: "You don't have permission to use this panel." No channel could be selected and no save confirmation was seen.

- Sticking point: "You don't have permission to use this panel." (both select and button)
- Would it work with 0 knowledge? **Partially.** The surface was found via help and was in English; but the permission wall blocked channel selection/saving.

### P4-6 Warn a member in English — Failed (attempted)

`f.modpanel` → "❌ Permission denied ... you need the following permission(s): `Timeout Members`." The panel never opened; the member selection / warn / reason flow could not be seen.

- Sticking point: Timeout Members permission error.
- Would it work with 0 knowledge? **No.** Without the panel opening, the English labels could not be verified either (the error itself was in English).

### P4-7 Leveling surface in English — Completed

`f.tur` → the Leveling category opened in English. Concrete information read: "Earn XP by talking and climb the leaderboard", "`/rank` = Your own level card and XP status", "`/leaderboard xp`", "`/level` = Button rank panel". The Try Example sub-step was also in English: "You can type like this: `/rank` — The rank query only shows information; your XP does not change."

- Sticking point: None.
- Would it work with 0 knowledge? **Yes.** It was reached in a single step from the tour category button.

## Pattern note

In this session the `p4` user did not appear to have Administrator / Timeout Members / panel-manage permissions: while the read surfaces (help, tour, language panel, log panel shell) were in English and working, the admin panels requiring writes (setup, modpanel, log saving) were closed by permission errors. All error texts were in English and gave corrective guidance. "English Admin" persona's inability to finish the setup task with this fixture should be read as a finding about the emulator persona/permission mapping rather than the product's language (manager's decision).

---

## APPENDIX — Transcript (taken with the client, verbatim)

# Emulator transcript — emu-3

- Persona: `p4` (p4)
- Language: `en`
- Server: Example Community

## Rounds

- **2026-12-13T12:00:01+00:00** `session acildi` -> persona=p4 locale=en
- **2026-12-13T12:00:05+00:00** `message @ 2026-12-13T12:00:02+00:00` -> bot: ❓ Interactive Help Center ❓
- **2026-12-13T12:00:07+00:00** `select @ 2026-12-13T12:00:06+00:00` -> mesaj guncellendi: ⚙️ Management & Settings ⚙️
- **2026-12-13T12:00:09+00:00** `button @ 2026-12-13T12:00:08+00:00` -> mesaj guncellendi: ⚙️ Management & Settings ⚙️
- **2026-12-13T12:00:13+00:00** `message @ 2026-12-13T12:00:10+00:00` -> komut calisti; bot: 🌐 Your language
- **2026-12-13T12:00:17+00:00** `message @ 2026-12-13T12:00:14+00:00` -> bot: ⚙️ SETUP ⚙️
- **2026-12-13T12:00:21+00:00** `message @ 2026-12-13T12:00:18+00:00` -> bot: ❌ Permission denied
- **2026-12-13T12:00:24+00:00** `button @ 2026-12-13T12:00:22+00:00` -> bot: **Example usage:** `f.setup`

Type `f.help setup` for correct usage.

Type `f.he
- **2026-12-13T12:00:28+00:00** `message @ 2026-12-13T12:00:25+00:00` -> komut calisti; bot: 🧭 Welcome to Kumiho — Quick Tour
- **2026-12-13T12:00:32+00:00** `message @ 2026-12-13T12:00:29+00:00` -> komut calisti; bot: 📝 Log System Setup
- **2026-12-13T12:00:35+00:00** `select @ 2026-12-13T12:00:33+00:00` -> bot: You don't have permission to use this panel.
- **2026-12-13T12:00:38+00:00** `button @ 2026-12-13T12:00:36+00:00` -> bot: You don't have permission to use this panel.
- **2026-12-13T12:00:42+00:00** `message @ 2026-12-13T12:00:39+00:00` -> bot: ❌ Permission denied
- **2026-12-13T12:00:45+00:00** `button @ 2026-12-13T12:00:43+00:00` -> bot: 📈 Leveling Commands📈
- **2026-12-13T12:00:48+00:00** `button @ 2026-12-13T12:00:46+00:00` -> bot: ▶️ Try Example: 📈 Leveling
- **2026-12-13T12:00:52+00:00** `message @ 2026-12-13T12:00:49+00:00` -> bot: ❌ Command not found
- **2026-12-13T12:00:56+00:00** `message @ 2026-12-13T12:00:53+00:00` -> komut calisti; bot: 🧭 Welcome to Kumiho — Quick Tour
- **2026-12-13T12:00:59+00:00** `button @ 2026-12-13T12:00:57+00:00` -> bot: 🔧 General Commands🔧

## Mesajlar

- `2026-12-13T12:00:03+00:00` **p4**: f.help
- `2026-12-13T12:00:04+00:00` **Kumiho (bot)**: ⚙️ Management & Settings ⚙️
- `2026-12-13T12:00:11+00:00` **p4**: f.language
- `2026-12-13T12:00:12+00:00` **Kumiho (bot)**: 🌐 Your language
- `2026-12-13T12:00:15+00:00` **p4**: f.help setup
- `2026-12-13T12:00:16+00:00` **Kumiho (bot)**: ⚙️ SETUP ⚙️
- `2026-12-13T12:00:19+00:00` **p4**: f.setup
- `2026-12-13T12:00:20+00:00` **Kumiho (bot)**: ❌ Permission denied
- `2026-12-13T12:00:23+00:00` **Kumiho (bot)**: **Example usage:** `f.setup`

Type `f.help setup` for correct usage.

Type `f.help` for the full command list.
- `2026-12-13T12:00:26+00:00` **p4**: f.tur
- `2026-12-13T12:00:27+00:00` **Kumiho (bot)**: 🧭 Welcome to Kumiho — Quick Tour
- `2026-12-13T12:00:30+00:00` **p4**: f.log
- `2026-12-13T12:00:31+00:00` **Kumiho (bot)**: 📝 Log System Setup
- `2026-12-13T12:00:34+00:00` **Kumiho (bot)**: You don't have permission to use this panel.
- `2026-12-13T12:00:37+00:00` **Kumiho (bot)**: You don't have permission to use this panel.
- `2026-12-13T12:00:40+00:00` **p4**: f.modpanel
- `2026-12-13T12:00:41+00:00` **Kumiho (bot)**: ❌ Permission denied
- `2026-12-13T12:00:44+00:00` **Kumiho (bot)**: 📈 Leveling Commands📈
- `2026-12-13T12:00:47+00:00` **Kumiho (bot)**: ▶️ Try Example: 📈 Leveling
- `2026-12-13T12:00:50+00:00` **p4**: f.asdfqwerxyz
- `2026-12-13T12:00:51+00:00` **Kumiho (bot)**: ❌ Command not found
- `2026-12-13T12:00:54+00:00` **p4**: f.tur
- `2026-12-13T12:00:55+00:00` **Kumiho (bot)**: 🧭 Welcome to Kumiho — Quick Tour
- `2026-12-13T12:00:58+00:00` **Kumiho (bot)**: 🔧 General Commands🔧
