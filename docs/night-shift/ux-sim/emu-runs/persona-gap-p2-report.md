# EMU-GAP-P2 — Blind Measurement: Join Gate + Appeals + Ticket Rating

- **Persona:** blind newcomer (knows only `f.help` / `f.tur` exist; SURFACE-tr.md allowed)
- **Method:** Emulator API only. No source code read (Commands/, core/, main.py, tests/ forbidden and not read).
- **Scenarios:** 1) Join gate verify button 2) Age filter rejection 3) Appeal form + DM-result notice 4) Ticket close satisfaction vote

## WALKTHROUGH

## WALKTHROUGH — Scenario 1: Join gate verify button (new member)

Blind route (newbie/member persona): `f.help` → help centre appears, but `f.help joingate` returns:
> "❌ **Moderasyon** kategorisini görüntülemek için yetkiniz yok veya bu kategoride kullanabileceğiniz bir komut bulunmuyor."
So a plain member cannot even discover the gate exists. As privileged persona `p2`: `f.joingate status` works and is rich (Kapalı, min age 0, avatar off, action=hold, spike off) — but there is **no verify field at all**. `f.joingate enable` → "Katılım kapısı artık açık."; `f.joingate age 7` → "7 günden daha genç hesaplar artık katılımda engelleniyor." Then `f.joingate status` again: **Kapalı / 0 gün** — status contradicts both confirmations. Verify: bare `f.joingate verify`, `aç`, `on`, `on genel Üye`, `Aç`, `true`, `1` all fail with the generic "ℹ️ Kullanım | Lütfen komut kullanımını kontrol edip tekrar deneyin." (Komut field repeats the same sentence, no syntax). Clicking the "❓ Örnek kullanım" button yields only `f.joingate verify [action] [channel] [role] [hold_seconds] [remind_seconds]`. Only the undocumented English `enable` works: `f.joingate verify enable genel Üye` → "Doğrulama butonu artık açık. Filtrelerden geçen yeni üyeler <#2001> kanalındaki butona basmak zorunda." After that, still no verify/gate button anywhere in state, status still Kapalı/0, `f.joingate holds` → "Bekletilen üye yok". **Expected:** gate message + persistent verify button a new member presses to get the role. **Actual:** nothing pressable ever appears; role never granted. Personas `admin`/`tester`/`moderator` additionally get "❌ Yetki reddedildi … Doğru kullanım için `f.help joingate` yazabilirsiniz" while `f.help joingate` itself says no permission — a loop (emu permission-seed caveat noted in earlier runs).

## WALKTHROUGH — Scenario 2: Age filter, fresh account

As p2, `age 7` confirmation is clear. Fresh sessions (p1/p3/p4/p5/newbie) each start with exactly one message: the DM welcome-tour embed. No rejection, no hold notice, no threshold, no "why", no next step, no appeal pointer — despite age=7 set in the admin session. **Expected:** fresh (<7d) account sees an understandable rejection/hold message naming the threshold rule. **Actual:** none (emu sessions are isolated and session-creation does not simulate a join event against another session's settings — recorded as observed, not assumed a real-Discord root cause).

