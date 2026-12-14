# Persona P1 (Acemi Uye / newcomer) — EMU R7 report (validation run)

Zero-knowledge run: the only commands I knew existed were `f.help` and `f.tur`
(everything else below was learned from surfaces shown to me: the welcome DM,
the tour fields, the help center). No product source was read; everything comes
from emulator STATE via `client.py`. Sessions: A = `emu-4`, B = `emu-11`
(both locale `tr`, persona `p1`), server `127.0.0.1:8799`. 17 acted steps;
each step was appended to `docs/night-shift/WALKTHROUGH.md` and committed
separately (`night(ux-sim): EMU-R7-P1 ...`, no push). Verbatim transcripts are
in the APPENDIX and in `persona-p1-transcript-r7.md`.

R7 is a validation run: R6's blocked legs (N19 no welcome DM, N1 mention
silence) are re-tested live after FIX-R6 + DEC-D1. Bottom line up front:
**the R6 dead legs are open through the protocol's intended forms** —
welcome DM on join, mention-act dispatch, suggestion/error replies instead of
silence — with two residual surface gaps (typed-mention message form, and
guidance-free error text for greetings/questions).

## Three-point live proof (R7 validation)

1. **Join / welcome DM (N19).** Opening a session fires `on_member_join`
   (transcript turn 1) and `messages[0]` is the bot welcome DM embed
   "Example Community sunucusuna hoş geldin, alex!" (channel `dm`, category
   buttons `tur:category:*`). Reproduced identically in fresh session B.
   Its buttons work: Genel category -> try-example preview (steps 2-3).
2. **Mention dispatch (DEC-D1).** Mention act `<@1009> help` -> real dispatch
   (`gercek dispatch (process_commands)` in transcript) -> interactive help
   center whose own text advertises `@Kumiho help [command]` (step 6).
   Mention act `<@1009> tur` in session B -> quick-tour panel (step 16).
   In R6 every mention form was silence.
3. **Mention error paths.** Misspelling `<@1009> hep` -> suggestion embed with
   a working Dene button that lands on help **in Turkish** (steps 8-9; the R6
   locale-flip-after-Dene does not reproduce here). Plain greeting/question
   mentions -> `❌ Komut bulunamadı!` reply instead of silence (steps 10-11).

Plus the session-isolation leg: creating/acting in session B left session A
byte-identical (21 messages before and after B's creation) and A still
answered afterwards (steps 15, 17).

## N19 — Joining a server, first 2 minutes (steps 1-4)

Step-by-step (what I did and why):

1. **Create session, read first surface.** Why: see what a brand-new member is
   shown before touching anything. Observed: exactly 1 message — the welcome
   DM (m1, `channel_id=dm`) with tour-category buttons and the reassurance
   that button answers are visible only to me. No welcome message appears in
   any guild channel. Guild roles (Kurucu, Moderatör, Üye, Destek) are listed,
   but STATE carries no member-role field.
2. **Clicked the welcome DM's Genel button** (`tur:category:genel`). Why: the
   DM itself invites choosing a category. Observed: ephemeral "Genel
   Komutları" embed listing /ping, /about, /avatar, /userinfo, /owners,
   /oda-kurulum with Örnekle Dene / Sonraki / Kategorilere Dön.
3. **Pressed Örnekle Dene** (`tur:try`). Why: promised safe example. Observed:
   ephemeral preview showing `/ping` as example text plus live latency
   fields; nothing posted to a guild channel.
4. **Ran `/userinfo`** (learned from the tour field "your join date and
   roles"). Why: check for an auto-role. Observed: "Roller (0) = N/A",
   "Standart üye" — this fresh member holds no roles. **No auto-role is
   granted or visible on the join surface** (absence proven on the surface the
   tour itself points to; whether a real guild could configure one is not
   observable here).

Verdict: **N19 R6 leg is OPEN for the welcome DM** (it is literally the first
bot message, in both sessions). Auto-role: absent on this surface.

### WHAT I WOULD HAVE EXPECTED (N19)

Exactly this shape — one unprompted welcome message with a door into the tour
— plus, ideally, one line in it naming the #genel/rules channel or saying
whether a role was granted. The DM does not mention any guild channel, and
/wuserinfo says Roller (0): a newcomer cannot tell if "everyone gets Üye
later" or if roles are purely manual.

## Mention behavior mid-session (DEC-D1 live) (steps 5-13)

1. **Bare mention `<@1009>` alone** (step 5). Why: the classic "does it
   answer?" ping. Observed: recorded, no bot reply, no hint what to type
   next (transcript: "no prefix matched, nothing dispatched").
2. **`<@1009> help`** (step 6). Why: R6's dead form. Observed: help center
   opened via real dispatch; embed advertises `@Kumiho help [command]`.
3. **`<@1009> f.help`** (steps 7-8). Why: belt-and-braces double prefix a
   newcomer who knows `f.` might type. Observed: NOT direct help — suggestion
   embed quoting the raw `<@1009> f.help` / `<@1009> help` strings, Dene
   button; Dene opens help in Turkish (no locale flip).
4. **`<@1009> hep`** (step 9). Why: dropped-letter misspelling leg. Observed:
   suggestion embed ("`<@1009> help` mi demek istediniz?") + Dene + footer.
5. **`<@1009> merhaba`** (step 10). Why: plain greeting leg. Observed: plain
   "❌ Komut bulunamadı!" — acknowledgement instead of R6 silence, but no
   suggestion and no pointer to help.
6. **`<@1009> Bugün etkinlik var mı?`** (step 11). Why: natural question.
   Observed: same "Komut bulunamadı!" — first word treated as a failed
   command; no answer, no help pointer.
7. **Typed literal mention in #genel `<@1009> tur`, then `<@1009> help`**
   (steps 12-13). Why: rule out mention-act-vs-typed differences. Observed:
   **silence both times** (transcript labels them "duz mesaj (bot yaniti
   yok)"). 
8. **Baseline `f.help` typed in #genel** (step 14). Why: control. Observed:
   help center replied in genel — guild prefix routing works; the typed-
   mention silence is form-specific on this emu surface (mention *act*
   dispatches via real `process_commands`; typed *message* acts carrying a
   mention are recorded as plain messages). I cannot claim real-Discord
   behavior from this: the transcript wording shows the emu message-act
   classifier treats those turns as plain chat, so this leg remains
   **blocked in emu for the typed form**, while the mention act proves the
   product prefix itself is live.

### WHAT I WOULD HAVE EXPECTED (mention)

- Bare `@bot` ping: one line like "Komutlar için `@bot help` yaz" instead of
  silence.
- `@bot f.help`: direct help (double prefix forgiven), or at least the
  suggestion without leaking raw `<@1009>` into the quoted text.
- Greeting/question after a mention: "Komut bulunamadı" is honest, but one
  appended pointer ("yardım için `@Kumiho help`") would turn a dead-end error
  into orientation — the suggestion embed already ends with exactly that
  footer, so the plain-error path is the inconsistent one.
- Typed mention == mention act: in real chat there is only one way to type a
  mention; if the emu message form cannot dispatch it, typed-mention
  verification stays blocked here regardless of the product prefix.

## Session isolation + reproducibility (steps 15-17)

Fresh session B created live: same welcome DM as messages[0]; A unchanged
(21 msgs, last m21) after B's creation; B mention-act `tur` -> tour panel;
back in A, `f.tur` in #genel -> tour panel, Turkish throughout (23 msgs).
No cross-session wipe observed.

### WHAT I WOULD HAVE EXPECTED (isolation)

Exactly this: a second join never disturbs the first session's surface.

## Verdict table (R6 blocked leg -> R7 live state)

| Leg | R6 | R7 live evidence |
|---|---|---|
| Welcome DM on join (N19) | absent, zero messages | OPEN: messages[0] welcome DM in A and B; buttons functional (steps 1-3, 15) |
| Auto-role on join | no evidence | still absent on surface: /userinfo Roller (0) (step 4) |
| Mention + command (DEC-D1) | silence | OPEN via mention act: help (step 6), tur in B (step 16) |
| Mention + misspelling | silence (mention form) | OPEN: suggestion embed + working Dene, TR kept (steps 7-9) |
| Mention + greeting/question | silence | OPEN but minimal: "Komut bulunamadı!", no help pointer (steps 10-11) |
| Bare mention | silence | still silence, transcript: no command word dispatched (step 5) |
| Typed mention as plain message in #genel | silence | still silence in emu; f.help baseline works (steps 12-14) |
| Session isolation while second session joins | (R6-era shared-DB hazard) | OPEN: A untouched, still functional (steps 15-17) |

## APPENDIX — Transcripts (verbatim)

### Session A (`emu-4`, steps 1-17)

# Emulator transcript — emu-4

- Persona: `p1` (alex)
- Dil: `tr`
- Sunucu: Example Community

## Turlar

- **2026-12-13T12:00:02+00:00** `session acildi` -> persona=p1 locale=tr; on_member_join dispatched; bot: 🎉 Example Community sunucusuna hoş geldin, alex!
- **2026-12-13T12:00:05+00:00** `button @ 2026-12-13T12:00:03+00:00` -> bot: 🔧 Genel Komutları🔧
- **2026-12-13T12:00:08+00:00** `button @ 2026-12-13T12:00:06+00:00` -> bot: ▶️ Örnekle Dene: 🔧 Genel
- **2026-12-13T12:00:12+00:00** `slash @ 2026-12-13T12:00:09+00:00` -> slash interaction (/userinfo): gercek dispatch (process_commands); bot: Kullanıcı Bilgisi | alex
- **2026-12-13T12:00:15+00:00** `mention @ 2026-12-13T12:00:13+00:00` -> mention act (<@1009>): bot mention with no command word: no prefix matched, nothing dispatched
- **2026-12-13T12:00:19+00:00** `mention @ 2026-12-13T12:00:16+00:00` -> mention act (<@1009> help): gercek dispatch (process_commands); bot: ❓ Etkileşimli Yardım Merkezi ❓
- **2026-12-13T12:00:23+00:00** `mention @ 2026-12-13T12:00:20+00:00` -> mention act (<@1009> f.help): gercek dispatch (process_commands); bot: 🤔 Bunu mu demek istediniz?
- **2026-12-13T12:00:26+00:00** `button @ 2026-12-13T12:00:24+00:00` -> bot: ❓ Etkileşimli Yardım Merkezi ❓
- **2026-12-13T12:00:30+00:00** `mention @ 2026-12-13T12:00:27+00:00` -> mention act (<@1009> hep): gercek dispatch (process_commands); bot: 🤔 Bunu mu demek istediniz?
- **2026-12-13T12:00:34+00:00** `mention @ 2026-12-13T12:00:31+00:00` -> mention act (<@1009> merhaba): gercek dispatch (process_commands); bot: ❌ Komut bulunamadı!
- **2026-12-13T12:00:38+00:00** `mention @ 2026-12-13T12:00:35+00:00` -> mention act (<@1009> Bugün etkinlik var mı?): gercek dispatch (process_commands); bot: ❌ Komut bulunamadı!
- **2026-12-13T12:00:41+00:00** `message kanal=2001 @ 2026-12-13T12:00:39+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:44+00:00** `message kanal=2001 @ 2026-12-13T12:00:42+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:48+00:00** `message kanal=2001 @ 2026-12-13T12:00:45+00:00` -> gercek dispatch (process_commands); bot: ❓ Etkileşimli Yardım Merkezi ❓
- **2026-12-13T12:00:52+00:00** `message kanal=2001 @ 2026-12-13T12:00:49+00:00` -> gercek dispatch (process_commands); bot: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur

## Mesajlar

- `2026-12-13T12:00:01+00:00` **Kumiho (bot)**: 🎉 Example Community sunucusuna hoş geldin, alex!
- `2026-12-13T12:00:04+00:00` **Kumiho (bot)**: 🔧 Genel Komutları🔧
- `2026-12-13T12:00:07+00:00` **Kumiho (bot)**: ▶️ Örnekle Dene: 🔧 Genel
- `2026-12-13T12:00:10+00:00` **alex**: /userinfo
- `2026-12-13T12:00:11+00:00` **Kumiho (bot)**: Kullanıcı Bilgisi | alex
- `2026-12-13T12:00:14+00:00` **alex**: <@1009>
- `2026-12-13T12:00:17+00:00` **alex**: <@1009> help
- `2026-12-13T12:00:18+00:00` **Kumiho (bot)**: ❓ Etkileşimli Yardım Merkezi ❓
- `2026-12-13T12:00:21+00:00` **alex**: <@1009> f.help
- `2026-12-13T12:00:22+00:00` **Kumiho (bot)**: 🤔 Bunu mu demek istediniz?
- `2026-12-13T12:00:25+00:00` **Kumiho (bot)**: ❓ Etkileşimli Yardım Merkezi ❓
- `2026-12-13T12:00:28+00:00` **alex**: <@1009> hep
- `2026-12-13T12:00:29+00:00` **Kumiho (bot)**: 🤔 Bunu mu demek istediniz?
- `2026-12-13T12:00:32+00:00` **alex**: <@1009> merhaba
- `2026-12-13T12:00:33+00:00` **Kumiho (bot)**: ❌ Komut bulunamadı!
- `2026-12-13T12:00:36+00:00` **alex**: <@1009> Bugün etkinlik var mı?
- `2026-12-13T12:00:37+00:00` **Kumiho (bot)**: ❌ Komut bulunamadı!
- `2026-12-13T12:00:40+00:00` **alex**: <@1009> tur
- `2026-12-13T12:00:43+00:00` **alex**: <@1009> help
- `2026-12-13T12:00:46+00:00` **alex**: f.help
- `2026-12-13T12:00:47+00:00` **Kumiho (bot)**: ❓ Etkileşimli Yardım Merkezi ❓
- `2026-12-13T12:00:50+00:00` **alex**: f.tur
- `2026-12-13T12:00:51+00:00` **Kumiho (bot)**: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur


### Session B (`emu-11`, steps 15-16)

# Emulator transcript — emu-11

- Persona: `p1` (alex)
- Dil: `tr`
- Sunucu: Example Community

## Turlar

- **2026-12-13T12:00:02+00:00** `session acildi` -> persona=p1 locale=tr; on_member_join dispatched; bot: 🎉 Example Community sunucusuna hoş geldin, alex!
- **2026-12-13T12:00:06+00:00** `mention @ 2026-12-13T12:00:03+00:00` -> mention act (<@1009> tur): gercek dispatch (process_commands); bot: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur

## Mesajlar

- `2026-12-13T12:00:01+00:00` **Kumiho (bot)**: 🎉 Example Community sunucusuna hoş geldin, alex!
- `2026-12-13T12:00:04+00:00` **alex**: <@1009> tur
- `2026-12-13T12:00:05+00:00` **Kumiho (bot)**: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur

