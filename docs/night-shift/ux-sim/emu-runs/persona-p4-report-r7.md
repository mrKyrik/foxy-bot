# EMU-R7 Persona P4 Report — i18n residue + ephemeral verification (N13a / N13d / N14)

- Persona: `p4` (admin), session locale `en`, emulator session `emu-6` (server `127.0.0.1:8799`), server "Example Community". Own isolated session; no other session was touched.
- Precondition: `git merge main` first (clean merge to `18bcdb2`; emulator carries FIX-R6-HA/HB/HC).
- Zero-knowledge rule kept: I started knowing only `f.help` and `f.tur`. I did not open product source (`Commands/`, `core/`, `main.py`, `tests/`). The emulator README/client were the driver; every button/select id below was read from STATE, never invented. The language command was found on screen inside Help (step 6), not from prior knowledge of this run's scenario lines.
- 21 acts total (plus state reads). Every act says what I did and why. Full transcript is appended at the end; raw STATE values (ephemeral flags, labels) are quoted per step.
- This is an R7 verification run: each leg below states whether the R6-blocked behaviour now opens, with transcript/STATE evidence, or is still blocked.

## N13d — Daily claim → language switch → immediate retry: does the cooldown hold?

Steps and why:

1. `f.daily` (EN, first claim) — why: establish the claim whose cooldown must survive a language switch. Result m5: "✅ Daily Reward Claimed — **729 coin** earned! Come back tomorrow for your next reward.", wallet field `` `729` coin ``.
2. `f.daily` again (EN, same-language control) — why: prove the cooldown holds *before* any switch in this same session, so the DE leg is not ambiguous. Result m7: "⚠️ Wait Time — Wait **23h 59m 56s** to claim your daily reward again." Blocked.
3. Language switch EN→DE (steps 7–8 in the master list: `f.language` panel m9 → user button `lang_de` only; server-default `guild_*` buttons deliberately untouched). Panel re-rendered in place in German: "🌐 Deine Sprache", "✅ Sprache auf Deutsch eingestellt".
4. `f.daily` immediately after the switch (m10/m11) — why: the N13d test proper. **Result: the cooldown still holds.** Reply: "⚠️ Wartezeit — Warte **23h 59m 42s**, um deine Tagesbelohnung erneut abzuholen." — fully German, countdown consistent with the control leg, and no second payout.
5. Cross-check later via slash `/wallet` (step 16): Wallet/Bank/Total = **729 / 0 / 729** — exactly one claim's worth. In R6 the wallet showed only the second (DE) award (869) instead of the stack; here the balance matches the single granted claim, corroborating that no DE re-claim slipped through.

Verdict: **N13d leg OPEN (fixed).** R6's "second successful claim after a language switch" does not reproduce; the cooldown survives the switch and its message is fully in the new language.

### WHAT I EXPECTED (NE OLMASINI BEKLERDIM)

Exactly what happened: claim in EN, switch to DE, retry → still blocked, with the wait message in German. Changing language must never re-arm a reward, and the remaining-time/total must stay consistent across surfaces (claim embed, wait embed, wallet).

## N13a — Switch to DE, unknown command: suggestion "retry" button label language

Steps and why:

1. (Continuing in DE from N13d step 3.)
2. `f.hepl` (typo command, m12/m13) — why: trigger the command-suggestion flow. Result: fully German suggestion — "🤔 Meintest du das? Kein Befehl mit dem Namen `hepl`. Meintest du `f.help`?", footer "Für die Befehlsliste: f.help".
3. Button label inspection in STATE (m13 embed): `commandsuggestion:try_again` label is "**Versuchen**" (style success, not disabled). In R6 this same button said Turkish "**Dene**" in both DE and FR sessions. **The label now follows the user's language.**
4. Clicked `commandsuggestion:try_again` — why: task asks to trigger the retry flow, not just read the label. Result m14: a new German help-center message "❓ Interaktives Hilfe-Center ❓" (the suggested `f.help` runs). Note: the original suggestion message m13 still shows the button as enabled afterwards — a minor residue, but the flow works.
5. EN cross-check in the slash leg (step 18): `/hepl` → suggestion with retry label "**Try**". Turkish "Dene" appears in neither DE nor EN rendering.

Verdict: **N13a leg OPEN (fixed).** Retry button localizes (DE "Versuchen", EN "Try") and clicking it executes the suggested command.

### WHAT I EXPECTED (NE OLMASINI BEKLERDIM)

What happened: the whole suggestion surface — body, footer, and the small retry button — in the switched language, and the retry click doing something sensible (running the suggested command). A Turkish button inside a German error is exactly the residue that makes a switched user distrust the switch; none remains here.

## N14 — Slash-only flow: are ephemeral flags visible in STATE?

Method: from step 12 on, no prefix message was typed. I switched back to EN with the panel button `lang_en` (an interaction, step 12), then used only slash acts plus panel controls. For every bot reply I inspected both levels in STATE: message-level `ephemeral` and embed-level `ephemeral`.

Findings per surface:

- **Help panel via slash `/help`** (m16): message-level `ephemeral` **absent** (None), embed-level **`false`**. Selecting a category on it (step 14, edits m16 in place to "📜 General 📜") also `false`. So the help panel is honestly flagged *public* at embed level — but a slash-only user still cannot tell from a missing message-level marker whether a reply is private; only the embed key answers it. The panel text also still instructs a slash user to type `f.help [command]`.
- **Slash error `/daily`** (cooldown, m18): embed `ephemeral=false`, message-level absent. The error is flagged public, not ephemeral.
- **Slash `/wallet`** (m20), **`/ping`** (m22), **`/hepl`** suggestion (m24): all embed `ephemeral=false`, message-level absent. Consistent public marking.
- **Tour opening panel via slash `/tur`** (m26): text and footer claim "visible **only to you** (ephemeral)" / "Answers are only visible to you • Kumiho Tour", yet embed `ephemeral=false` and no message-level marker. **Claim/flag mismatch on the opening panel** (same for the session-open welcome DM m1, embed `false`).
- **Tour interactions are the positive proof the flag now works end-to-end:**
  - Button `tur:category:genel` on m26 → **new message m27** "🔧 General Commands🔧" with message-level `ephemeral=True` **and** embed-level `ephemeral=True`; the opening panel m26 is untouched (separate ephemeral message, exactly the README contract).
  - Button `tur:try` on m27 → new message m28 "▶️ Try Example: 🔧 General", again `True`/`True`.

Verdict: **N14 leg PARTIALLY OPEN.** FIX-R6-HB's surface honesty works where a response is genuinely ephemeral: the flag is visible at both levels in STATE (m27, m28), and every embed now carries an explicit `ephemeral` true/false instead of R6's absent-everywhere. Two residues remain: (a) message-level remains absent (None) on public replies — only the embed key distinguishes; (b) the tour *opening* panel (and welcome DM) claim "only you see this" while flagged `false` — the claim text and the flag disagree on the very first surface a newcomer sees.

### WHAT I EXPECTED (NE OLMASINI BEKLERDIM)

Every reply telling the truth about its visibility in STATE: ephemeral-only content flagged `true` at a level I can read without opening every embed, public content flagged `false`, and — most importantly — no surface saying "only visible to you" while sitting in the channel flagged public. The interaction followups (m27/m28) meet this bar; the opening panels (m1, m26) do not yet.

## Master act list (21 acts, with why)

1. Session create (`p4`, `en`) — why: isolated own session; read the opening surface. Welcome DM m1: embed `ephemeral=false` despite "only you see" text.
2. `f.help` — why: baseline entry point (one of my two starting commands). English help center m3; select values still Turkish strings.
3. `f.daily` — why: N13d claim (EN). Success, 729 (m5).
4. `f.daily` — why: same-language cooldown control. Blocked EN (m7).
5. Select `help:category=Yönetim ve Ayarlar` (value exactly as in STATE) — why: zero-knowledge search for a language control. Panel → Management & Settings p.1/2, edited in place.
6. Button `help:next` — why: continue the on-screen search. Page 2/2 lists ``f.[language|dil]`` "Open the language panel (ephemeral)."
7. `f.language` — why: screen-found command; open the panel (m9).
8. Button `lang_de` — why: switch user preference to DE (never the `guild_*` server buttons). Panel re-renders German in place.
9. `f.daily` — why: N13d test. Blocked in German, 23h 59m 42s (m11).
10. `f.hepl` — why: N13a test. German suggestion; retry button "**Versuchen**" (m13).
11. Button `commandsuggestion:try_again` — why: trigger the retry flow. Opens German help center (m14).
12. Button `lang_en` — why: return to EN by interaction only, starting the slash-only leg. Panel confirms EN in place.
13. Slash `/help` — why: N14 help-panel ephemeral check. m16: embed `false`, msg-level absent.
14. Select `help:category=General` on m16 — why: category interaction under slash-only rules. Edits in place, embed `false`.
15. Slash `/daily` — why: slash error ephemeral check. Cooldown error m18, embed `false`.
16. Slash `/wallet` — why: balance cross-check for N13d + ephemeral check. Total 729 = single claim (m20).
17. Slash `/ping` — why: ordinary public slash reply contrast. Embed `false` (m22).
18. Slash `/hepl` — why: slash suggestion + retry label in EN. Label "**Try**" (m24).
19. Slash `/tur` — why: tour opening panel claim vs flag. Claims ephemeral, flagged `false` (m26).
20. Button `tur:category:genel` — why: interaction followup ephemeral proof. New m27, `True`/`True`.
21. Button `tur:try` — why: second interaction followup. New m28, `True`/`True`.

## Summary of findings (worst first)

1. **Claim/flag mismatch on opening panels (N14 residue):** welcome DM (m1) and `/tur` panel (m26) say "only you see this (ephemeral)" while STATE flags embed `ephemeral=false` with no message-level marker. A user trusting the text would be wrong about visibility on the first surface they meet.
2. **Message-level ephemeral stays absent on public replies:** embed-level `false` is now always present (R6's absent-everywhere is fixed), and genuine ephemeral followups carry `True` at both levels (m27, m28) — but a reader must open the embed key; the message itself carries no marker when public.
3. **N13d FIXED:** daily cooldown survives EN→DE switch (German wait message, consistent countdown), and `/wallet` total (729) matches exactly one claim — R6's double-claim + non-stacking balance do not reproduce.
4. **N13a FIXED:** suggestion retry button localizes — DE "**Versuchen**", EN "**Try**" (R6: Turkish "Dene" in both) — and clicking it runs the suggested command. Minor residue: the used suggestion message (m13) still shows its button enabled.
5. Carried-over minors, unchanged: help category select *values* are Turkish strings under English/German labels; `/help` panel text still tells slash users to type `f.help [command]`; language panel listed "(ephemeral)" in Help while its embed is `false` (consistent with finding 1's pattern).

## Appendix — full transcript (emu-6)


```
# Emulator transcript — emu-6

- Persona: `p4` (admin)
- Dil: `en`
- Sunucu: Example Community

## Turlar

- **2026-12-13T12:00:02+00:00** `session acildi` -> persona=p4 locale=en; on_member_join dispatched; bot: 🎉 Welcome to Example Community, admin!
- **2026-12-13T12:00:06+00:00** `message @ 2026-12-13T12:00:03+00:00` -> gercek dispatch (process_commands); bot: ❓ Interactive Help Center ❓
- **2026-12-13T12:00:10+00:00** `message @ 2026-12-13T12:00:07+00:00` -> gercek dispatch (process_commands); bot: ✅ Daily Reward Claimed
- **2026-12-13T12:00:14+00:00** `message @ 2026-12-13T12:00:11+00:00` -> gercek dispatch (process_commands); bot: ⚠️ Wait Time
- **2026-12-13T12:00:16+00:00** `select @ 2026-12-13T12:00:15+00:00` -> mesaj guncellendi: ⚙️ Management & Settings ⚙️
- **2026-12-13T12:00:18+00:00** `button @ 2026-12-13T12:00:17+00:00` -> mesaj guncellendi: ⚙️ Management & Settings ⚙️
- **2026-12-13T12:00:22+00:00** `message @ 2026-12-13T12:00:19+00:00` -> gercek dispatch (process_commands); bot: 🌐 Your language
- **2026-12-13T12:00:24+00:00** `button @ 2026-12-13T12:00:23+00:00` -> mesaj guncellendi: 🌐 Deine Sprache
- **2026-12-13T12:00:28+00:00** `message @ 2026-12-13T12:00:25+00:00` -> gercek dispatch (process_commands); bot: ⚠️ Wartezeit
- **2026-12-13T12:00:32+00:00** `message @ 2026-12-13T12:00:29+00:00` -> gercek dispatch (process_commands); bot: 🤔 Meintest du das?
- **2026-12-13T12:00:35+00:00** `button @ 2026-12-13T12:00:33+00:00` -> bot: ❓ Interaktives Hilfe-Center ❓
- **2026-12-13T12:00:37+00:00** `button @ 2026-12-13T12:00:36+00:00` -> mesaj guncellendi: 🌐 Your language
- **2026-12-13T12:00:41+00:00** `slash @ 2026-12-13T12:00:38+00:00` -> slash interaction (/help): gercek dispatch (process_commands); bot: ❓ Interactive Help Center ❓
- **2026-12-13T12:00:43+00:00** `select @ 2026-12-13T12:00:42+00:00` -> mesaj guncellendi: 📜 General 📜
- **2026-12-13T12:00:47+00:00** `slash @ 2026-12-13T12:00:44+00:00` -> slash interaction (/daily): gercek dispatch (process_commands); bot: ⚠️ Wait Time
- **2026-12-13T12:00:51+00:00** `slash @ 2026-12-13T12:00:48+00:00` -> slash interaction (/wallet): gercek dispatch (process_commands); bot: 💰 admin Balance
- **2026-12-13T12:00:55+00:00** `slash @ 2026-12-13T12:00:52+00:00` -> slash interaction (/ping): gercek dispatch (process_commands); bot: 🏓 Pong!
- **2026-12-13T12:00:59+00:00** `slash @ 2026-12-13T12:00:56+00:00` -> slash interaction (/hepl): gercek dispatch (process_commands); bot: 🤔 Did you mean this?
- **2026-12-13T12:01:03+00:00** `slash @ 2026-12-13T12:01:00+00:00` -> slash interaction (/tur): gercek dispatch (process_commands); bot: 🧭 Welcome to Kumiho — Quick Tour
- **2026-12-13T12:01:06+00:00** `button @ 2026-12-13T12:01:04+00:00` -> bot: 🔧 General Commands🔧
- **2026-12-13T12:01:09+00:00** `button @ 2026-12-13T12:01:07+00:00` -> bot: ▶️ Try Example: 🔧 General

## Mesajlar

- `2026-12-13T12:00:01+00:00` **Kumiho (bot)**: 🎉 Welcome to Example Community, admin!
- `2026-12-13T12:00:04+00:00` **admin**: f.help
- `2026-12-13T12:00:05+00:00` **Kumiho (bot)**: ⚙️ Management & Settings ⚙️
- `2026-12-13T12:00:08+00:00` **admin**: f.daily
- `2026-12-13T12:00:09+00:00` **Kumiho (bot)**: ✅ Daily Reward Claimed
- `2026-12-13T12:00:12+00:00` **admin**: f.daily
- `2026-12-13T12:00:13+00:00` **Kumiho (bot)**: ⚠️ Wait Time
- `2026-12-13T12:00:20+00:00` **admin**: f.language
- `2026-12-13T12:00:21+00:00` **Kumiho (bot)**: 🌐 Your language
- `2026-12-13T12:00:26+00:00` **admin**: f.daily
- `2026-12-13T12:00:27+00:00` **Kumiho (bot)**: ⚠️ Wartezeit
- `2026-12-13T12:00:30+00:00` **admin**: f.hepl
- `2026-12-13T12:00:31+00:00` **Kumiho (bot)**: 🤔 Meintest du das?
- `2026-12-13T12:00:34+00:00` **Kumiho (bot)**: ❓ Interaktives Hilfe-Center ❓
- `2026-12-13T12:00:39+00:00` **admin**: /help
- `2026-12-13T12:00:40+00:00` **Kumiho (bot)**: 📜 General 📜
- `2026-12-13T12:00:45+00:00` **admin**: /daily
- `2026-12-13T12:00:46+00:00` **Kumiho (bot)**: ⚠️ Wait Time
- `2026-12-13T12:00:49+00:00` **admin**: /wallet
- `2026-12-13T12:00:50+00:00` **Kumiho (bot)**: 💰 admin Balance
- `2026-12-13T12:00:53+00:00` **admin**: /ping
- `2026-12-13T12:00:54+00:00` **Kumiho (bot)**: 🏓 Pong!
- `2026-12-13T12:00:57+00:00` **admin**: /hepl
- `2026-12-13T12:00:58+00:00` **Kumiho (bot)**: 🤔 Did you mean this?
- `2026-12-13T12:01:01+00:00` **admin**: /tur
- `2026-12-13T12:01:02+00:00` **Kumiho (bot)**: 🧭 Welcome to Kumiho — Quick Tour
- `2026-12-13T12:01:05+00:00` **Kumiho (bot)**: 🔧 General Commands🔧
- `2026-12-13T12:01:08+00:00` **Kumiho (bot)**: ▶️ Try Example: 🔧 General


```
