# Persona P1 (Acemi Uye / newcomer) — EMU R6 report

Zero-knowledge run: the only commands I knew existed were `f.help` and `f.tur`.
No product source was read; everything below comes from the emulator state
surfaces I was shown. Sessions: A = `emu-11`, B = `emu-14` (both locale `tr`,
persona `p1`), server `127.0.0.1:8799`. 26 acted steps (well over the 12-action
minimum); each step was appended to `docs/night-shift/WALKTHROUGH.md` and
committed separately (`night(ux-sim): EMU-R6-P1 ...`, no push). Full verbatim
transcripts of both sessions are in the APPENDIX.

## N19 — Joining a server, first 2 minutes (Session A, steps 1–5)

Step-by-step (what I did and why):

1. **Create session, read the first surface.** Why: see what a brand-new member
   is shown before touching anything. Observed: zero messages. No welcome
   message in `#genel`, no welcome DM, no "start here" pointer, no auto-role
   notice. The channel list (#genel, #duyurular, #mod-log, #ticketler, DM) has
   no topics. The only guidance is a driver hint naming four commands
   (`f.help, f.tur, f.ping, f.modpanel`) — two of which (`f.ping`,
   `f.modpanel`) a newcomer has never heard of, and a hint is not something a
   real user sees.
2. **Typed `merhaba, yeni geldim` in the main channel.** Why: this is the first
   thing a real newcomer does. Observed: my message only; no bot reaction, no
   greeting, no orientation.
3. **Typed `f.help`** (one of the two commands I know). Observed: the
   interactive help center opened and its text says "Hoş geldin!" — but only
   because I already knew to ask. Buttons `help:prev` / `help:page` /
   `help:next` are all **disabled** (page 1/1), which looks broken to a first
   timer even though the category select works.
4. **Said `merhaba` in DM.** Why: check for a join DM. Observed: silence — no
   welcome DM exists on the surface I can see.
5. **Typed `f.tur`.** Observed: the quick-tour panel opened; genuinely
   newcomer-friendly copy ("Korkmana gerek yok… bir şey bozulmaz"). But again:
   only reachable if you already know the exact string `f.tur`. Nothing in the
   first surface pointed me to it.

Verdict: **orientation is pull-only.** A newcomer who does not already know
`f.help`/`f.tur` gets literally nothing in the first two minutes: no welcome
message, no DM, no rule/channel pointer, no auto-role evidence.

### WHAT I WOULD HAVE EXPECTED (N19)

A single welcome message in the main channel (or a DM) on join saying, in one
line, "welcome — start with `f.tur` or `f.help`; rules/screens are in #…",
without me having to know a command first. The tour panel itself is good —
it just needs an unprompted door into it.

## N1 — Mentioning the bot mid-conversation (Session A, steps 6–9)

1. **Mention + natural question** (`<@1009> Bugun etkinlik var mi?`, via the
   mention act). Why: how people actually talk to a bot in chat. Observed:
   **silence** — no reply, no hint that commands exist.
2. **Mention + known command** (`<@1009> f.help`). Why: test whether a mention
   works at all when followed by a real command. Observed: **silence**. The
   mention prefix swallows the command.
3. **Typed the mention literally as a normal message** (`<@1009> f.tur`).
   Why: rule out that the mention act form differs from typing it myself.
   Observed: **silence** again.
4. **Plain bot name, no @** (`Kumiho bugun etkinlik var mi?`). Why: the most
   natural chat form of all. Observed: **silence**.

Verdict: **mention chat is a dead end.** Every natural way of addressing the
bot mid-conversation (`@Kumiho <question>`, `@Kumiho f.help`, typed mention,
bare name) produced no bot reply at all — not even a "try `f.help`" nudge.
(The emulator README states the mention form is silent because the product
prefix is only `f.`; the transcript confirms this is the real surface
behavior, so I report it as absence, not success.)

### WHAT I WOULD HAVE EXPECTED (N1)

At minimum: `@Kumiho f.help` working (mention as an accepted prefix), and for
a plain question either a short answer or one line like "`f.help` ile
komutlara bakabilirsin". Total silence reads as "bot is broken/dead" to a
newcomer.

## N5 — Reactions on messages (Session A, steps 10–12)

1. **Emoji reply to the bot's tour message** (`👍` with reply_to=m6). Why: no
   reaction control exists anywhere in STATE, so an emoji reply is the closest
   gesture a user surface offers. Observed: a plain user message; no reaction
   attached to the bot message, no bot acknowledgment.
2. **Emoji reply to my own message** (`🎉`, reply_to=m5). Observed: same —
   plain message, nothing attached.
3. **Inspection + driver probe.** Every STATE message (mine and the bot's)
   has keys `author/content/embeds/id/timestamp` only — no `reactions` field
   ever appeared. A raw protocol probe (`{"type":"reaction",...}` on m6) was
   answered with an `ok:true` envelope, but the transcript itself records
   `reaction -> bilinmeyen eylem turu: reaction` ("unknown action type") and
   the message gained no reactions. So the `ok` was hollow.

Verdict: **reactions do not exist on this surface.** There is no reaction
affordance in STATE, no reaction act type in the client contract, and the one
probe that returned success changed nothing. A dead end — nothing malicious,
but a newcomer hovering a message looking for 👍 finds no way to leave one.

### WHAT I WOULD HAVE EXPECTED (N5)

Nothing elaborate: either a real reaction (👍 shows under the tour/help
message), or — if reactions are intentionally unsupported — the surface simply
not suggesting them. What I would not expect is a silent dead end where the
only available gesture (emoji reply) produces a stray chat message instead.

## N2 — Spelling variations (Session B, steps 13–26)

Fresh session B so each typo's outcome is attributable. Baseline: exact
`f.help` / `f.tur` work (Session A). Results:

| Input | Why I tried it | Outcome |
|---|---|---|
| `F.HELP` (step 14) | ALL-CAPS typing | **Silent.** No reply, no suggestion. |
| `f .help` (step 15) | space before the dot | **Silent.** |
| `f. help` (step 16) | space after the dot | **Silent.** |
| `f.TUR` (step 17) | caps command, lowercase prefix | Not-found embed: "`f.TUR` adında bir komut bulunamadı. `f.tur` mi demek istediniz?" + **Dene** button. |
| `␣␣f.tur␣␣` (step 18) | sloppy spacing around a correct command | **Silent** — leading spaces kill it (the stored message shows trimmed `f.tur`, yet no reply). |
| `ftur` (step 19) | forgot the dot | **Silent.** |
| `f.tur!` (step 20) | punctuation glued on | Suggestion embed for `f.tur` + Dene button (same shape as step 17). |
| **Dene button** (step 21) | press the suggestion's button expecting it to run `f.tur` | It did run the tour — **but in English**, in a `tr` session. |
| `f..help` (step 22) | double dot | Suggestion embed ("No command named `.help`. Did you mean `f.help`?") — again **English**, button label still Turkish "Dene". |
| `help` (step 23) | no prefix, bare word | **Silent.** |
| `f.help␣` trailing space (step 24) | isolate step 18 | Worked — help center opened (in English, see below). Trailing space is fine; it was the leading space in step 18 that killed the command. |
| `f.tur` again (step 25) | check if the language flip from step 21 sticks | **It sticks.** Tour now renders fully in English. |
| `f.Tur` (step 26) | mixed-case command name | Suggestion embed (English) — command names are case-sensitive. |

Findings:

1. **Two-tier typo handling.** Typos *after* a valid `f.` prefix
   (`f.TUR`, `f.tur!`, `f..help`, `f.Tur`) get a genuinely helpful
   "did you mean" embed with a working **Dene** button that actually runs the
   suggested command. Typos *at or before* the prefix (`F.HELP`, `f .help`,
   `f. help`, `␣␣f.tur`, `ftur`, bare `help`) get **total silence** — no
   suggestion, no hint. The `F.HELP` vs `f.TUR` asymmetry is the sharpest
   example: same caps idea, opposite outcomes, decided entirely by the prefix
   letter's case. A newcomer cannot predict which mistakes the bot will
   forgive.
2. **Leading whitespace is fatal** (step 18), trailing whitespace is not
   (step 24). The message is even stored trimmed, so there is no visible
   reason for the silence.
3. **Locale flip after Dene (steps 21–26).** Pressing the suggestion's Dene
   button switched this `tr` session's bot replies to English permanently
   (tour, help, suggestions all English afterwards; the Dene button label
   itself stayed Turkish, so the mix is visible). Session A, which never
   pressed Dene, stayed Turkish throughout. A Turkish newcomer who makes a
   typo and accepts the bot's own suggestion is rewarded with a language
   change.

### WHAT I WOULD HAVE EXPECTED (N2)

- Consistent forgiveness: `F.HELP`, `f .help`, ` f.tur`, `ftur` either work or
  get the same "did you mean" nudge as `f.TUR` does — not silence. Silence is
  indistinguishable from "bot is broken".
- The Dene button keeping the session's language (Turkish in, Turkish out).

## APPENDIX — Transcripts (verbatim)

### Session A (`emu-11`, steps 1–12)

# Emulator transcript — emu-11

- Persona: `p1` (alex)
- Dil: `tr`
- Sunucu: Example Community

## Turlar

- **2026-12-13T12:00:01+00:00** `session acildi` -> persona=p1 locale=tr
- **2026-12-13T12:00:04+00:00** `message @ 2026-12-13T12:00:02+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:08+00:00** `message @ 2026-12-13T12:00:05+00:00` -> gercek dispatch (process_commands); bot: ❓ Etkileşimli Yardım Merkezi ❓
- **2026-12-13T12:00:11+00:00** `message kanal=dm @ 2026-12-13T12:00:09+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:15+00:00** `message @ 2026-12-13T12:00:12+00:00` -> gercek dispatch (process_commands); bot: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- **2026-12-13T12:00:18+00:00** `mention @ 2026-12-13T12:00:16+00:00` -> mention act (<@1009> Bugun etkinlik var mi?): bot mention: urun prefix'i yalniz 'f.' (when_mentioned yok); sessizlik gercek davranis
- **2026-12-13T12:00:21+00:00** `mention @ 2026-12-13T12:00:19+00:00` -> mention act (<@1009> f.help): bot mention: urun prefix'i yalniz 'f.' (when_mentioned yok); sessizlik gercek davranis
- **2026-12-13T12:00:24+00:00** `message @ 2026-12-13T12:00:22+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:27+00:00** `message @ 2026-12-13T12:00:25+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:30+00:00** `message @ 2026-12-13T12:00:28+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:33+00:00** `message @ 2026-12-13T12:00:31+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:35+00:00** `reaction @ 2026-12-13T12:00:34+00:00` -> bilinmeyen eylem turu: reaction

## Mesajlar

- `2026-12-13T12:00:03+00:00` **alex**: merhaba, yeni geldim
- `2026-12-13T12:00:06+00:00` **alex**: f.help
- `2026-12-13T12:00:07+00:00` **Kumiho (bot)**: ❓ Etkileşimli Yardım Merkezi ❓
- `2026-12-13T12:00:10+00:00` **alex**: merhaba
- `2026-12-13T12:00:13+00:00` **alex**: f.tur
- `2026-12-13T12:00:14+00:00` **Kumiho (bot)**: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- `2026-12-13T12:00:17+00:00` **alex**: <@1009> Bugun etkinlik var mi?
- `2026-12-13T12:00:20+00:00` **alex**: <@1009> f.help
- `2026-12-13T12:00:23+00:00` **alex**: <@1009> f.tur
- `2026-12-13T12:00:26+00:00` **alex**: Kumiho bugun etkinlik var mi?
- `2026-12-13T12:00:29+00:00` **alex**: 👍
- `2026-12-13T12:00:32+00:00` **alex**: 🎉


### Session B (`emu-14`, steps 13-26)

# Emulator transcript — emu-14

- Persona: `p1` (alex)
- Dil: `en`
- Sunucu: Example Community

## Turlar

- **2026-12-13T12:00:01+00:00** `session acildi` -> persona=p1 locale=tr
- **2026-12-13T12:00:04+00:00** `message @ 2026-12-13T12:00:02+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:07+00:00** `message @ 2026-12-13T12:00:05+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:10+00:00** `message @ 2026-12-13T12:00:08+00:00` -> gercek dispatch (process_commands) sessiz: urun ciktisi yok
- **2026-12-13T12:00:14+00:00** `message @ 2026-12-13T12:00:11+00:00` -> gercek dispatch (process_commands); bot: 🤔 Bunu mu demek istediniz?
- **2026-12-13T12:00:17+00:00** `message @ 2026-12-13T12:00:15+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:20+00:00** `message @ 2026-12-13T12:00:18+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:24+00:00** `message @ 2026-12-13T12:00:21+00:00` -> gercek dispatch (process_commands); bot: 🤔 Bunu mu demek istediniz?
- **2026-12-13T12:00:27+00:00** `button @ 2026-12-13T12:00:25+00:00` -> bot: 🧭 Welcome to Kumiho — Quick Tour
- **2026-12-13T12:00:31+00:00** `message @ 2026-12-13T12:00:28+00:00` -> gercek dispatch (process_commands); bot: 🤔 Did you mean this?
- **2026-12-13T12:00:34+00:00** `message @ 2026-12-13T12:00:32+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:38+00:00** `message @ 2026-12-13T12:00:35+00:00` -> gercek dispatch (process_commands); bot: ❓ Interactive Help Center ❓
- **2026-12-13T12:00:42+00:00** `message @ 2026-12-13T12:00:39+00:00` -> gercek dispatch (process_commands); bot: 🧭 Welcome to Kumiho — Quick Tour
- **2026-12-13T12:00:46+00:00** `message @ 2026-12-13T12:00:43+00:00` -> gercek dispatch (process_commands); bot: 🤔 Did you mean this?

## Mesajlar

- `2026-12-13T12:00:03+00:00` **alex**: F.HELP
- `2026-12-13T12:00:06+00:00` **alex**: f .help
- `2026-12-13T12:00:09+00:00` **alex**: f. help
- `2026-12-13T12:00:12+00:00` **alex**: f.TUR
- `2026-12-13T12:00:13+00:00` **Kumiho (bot)**: 🤔 Bunu mu demek istediniz?
- `2026-12-13T12:00:16+00:00` **alex**:   f.tur  
- `2026-12-13T12:00:19+00:00` **alex**: ftur
- `2026-12-13T12:00:22+00:00` **alex**: f.tur!
- `2026-12-13T12:00:23+00:00` **Kumiho (bot)**: 🤔 Bunu mu demek istediniz?
- `2026-12-13T12:00:26+00:00` **Kumiho (bot)**: 🧭 Welcome to Kumiho — Quick Tour
- `2026-12-13T12:00:29+00:00` **alex**: f..help
- `2026-12-13T12:00:30+00:00` **Kumiho (bot)**: 🤔 Did you mean this?
- `2026-12-13T12:00:33+00:00` **alex**: help
- `2026-12-13T12:00:36+00:00` **alex**: f.help 
- `2026-12-13T12:00:37+00:00` **Kumiho (bot)**: ❓ Interactive Help Center ❓
- `2026-12-13T12:00:40+00:00` **alex**: f.tur
- `2026-12-13T12:00:41+00:00` **Kumiho (bot)**: 🧭 Welcome to Kumiho — Quick Tour
- `2026-12-13T12:00:44+00:00` **alex**: f.Tur
- `2026-12-13T12:00:45+00:00` **Kumiho (bot)**: 🤔 Did you mean this?
