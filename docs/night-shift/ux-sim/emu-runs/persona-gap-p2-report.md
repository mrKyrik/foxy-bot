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

## WALKTHROUGH — Scenario 3: Appeals (warned member)

Blind member guesses: `f.appeal` → "🤔 Bunu mu demek istediniz? `f.app` mi demek istediniz?" (misleading suggestion, no appeal command); `f.itiraz` → "❌ Komut bulunamadı!"; `f.form` → permission rejection. Admin route (p2): `f.form sablon` → "İtiraz formu hazır — İtiraz formu <#9002> kanalında hazır; üyeler butona tıklayıp itirazlarını gönderebilir." But the full state then holds only 3 messages and **no appeal button/message anywhere** — the promised button in #9002 never materializes. So the modal (case number/reason/evidence per SURFACE) is unreachable blind, and nowhere found says "staff result arrives by DM": the install message does not mention DM, and no member-visible text does. **Expected:** member finds form button, submits, confirmation states the result will come by DM. **Actual:** dead end at discovery + invisible button + no DM notice. Score-affecting caveat: panel-post materialization may be an emu limitation (same pattern as ticket panel below), but blind-measure reality is "not findable".

## WALKTHROUGH — Scenario 4: Ticket close → satisfaction vote

Discovery PASS: tour "🎫 Bilet" → "Örnekle Dene" explains "/ticket yalnızca bilgi gösterir; bilet paneldeki butona basılarak açılır." Admin (p2): `f.ticket` panel opens with real select options; "✨ Hızlı Kurulum" → "✅ Hızlı kurulum tamamlandı!"; "📩 Destek Paneli Gönder" → "✅ Ticket paneli bu kanala gönderildi!" — yet **no ticket-open button exists in state afterwards** (state buttons remain only the tour categories). Ticket therefore unreachable; close and rating-DM vote unreachable. Rating toggle itself: `f.ticket rating` (no arg) gives the best error of the run ("❌ Eksik bilgi … **Örnek kullanım:** `f.ticket rating <status>`"); `f.ticket rating on` → "Memnuniyet oyu DM'i artık **açık**." But `enable` and Turkish `aç` both silently produced "artık **kapalı**" — a Turkish admin typing `aç` turns the rating OFF while the confirmation reads as success. Member-side `f.ticket rating on` → "❌ Yetki Yok — Bu işlemi yapabilmek için bilet sahibi veya yetkili olmalısınız." (odd framing for a guild-wide setting).

## Score table (blind steps)

| Scenario | Steps passed / total | Notes |
|---|---|---|
| S1 Join gate verify | 3/8 | status+enable+age confirmations pass; verify syntax discovery, status consistency, button visibility, press+role fail |
| S2 Age filter fresh join | 1/4 | admin set+message passes; join rejection/wording/next-step fail |
| S3 Appeals | 1/5 | admin install confirmation passes; discovery, button, modal submit, DM notice fail |
| S4 Ticket + rating | 3/7 | tour explanation, setup panel, rating on+missing-arg error pass; panel button, open, close, vote fail (rating `aç` inversion counted in friction) |
| **Total** | **8/24** | Emu-materialization caveats apply where noted; wording/discoverability findings are persona-visible facts |

## Top 5 frictions

1. **Status lies by omission/contradiction:** after enable+age7+verify-enable confirmations, `f.joingate status` still shows Kapalı/0 gün and never lists verify state; `holds` stays empty.
2. **Verify syntax is English-only and undiscoverable:** `enable` works; `aç/on/Aç/true/1` fail with a generic usage embed whose Komut field repeats the error sentence. The help button gives brackets, not accepted values.
3. **Joining member sees no gate at all:** fresh sessions show only the welcome tour DM — no hold, rejection, verify button, or role; members also cannot discover `joingate` via `f.help` (hidden-category message).
4. **"Posted/ready" panels have no visible button:** appeal form in #9002 and ticket panel both confirm posting, yet no button message exists in state; member guesses (`f.appeal`→`f.app`, `f.itiraz`, info-only `/ticket`) all dead-end.
5. **Rating toggle inversion risk:** `f.ticket rating aç` (and `enable`) turn the satisfaction DM OFF; only literal `on` turns it on — silent intent inversion for Turkish admins. Permission rejections (`admin`/`tester` personas, member rating) also never name the required permission/role.

## Method / limits

Emu restarted fresh from this worktree (old listeners killed). Only SURFACE-tr.md + `f.help`/`f.tur` + visible buttons used; no bot source read. Emu sessions are isolated per persona and panel messages may not materialize in emu state — items depending on that are flagged above rather than claimed as real-Discord defects. Wording, error-text, and discoverability observations are direct state output.
