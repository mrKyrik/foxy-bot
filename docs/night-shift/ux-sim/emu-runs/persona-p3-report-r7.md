# EMU-R7-P3 Report — Log + language chain verification (N7 / N20), post-FIX-R6

- Sessions: `emu-5` (persona_id=`p3` deniz, locale=`tr`, main session) and `emu-10` (p3, locale=`en`, EN-guild-default probe + isolation check), server `http://127.0.0.1:8799` (Example Community; channels #genel 2001, #duyurular 2002, #mod-log 2003, #ticketler 2004, DM). First step `git merge main` (local main with FIX-R6-HA/HB/HC).
- Actions: **54 turns** (41 in emu-5, 13 in emu-10, counted from the transcripts), `act hatasi` lines: **0**. Requirement ≥12 ✓.
- Zero knowledge: only `f.help` and `f.tur` known at start; product source not read (Commands/, core/, main.py, tests/ untouched). Driver: emu README + `client.py` only.
- Transcripts: `persona-p3-transcript-r7.md` (emu-5), `persona-p3-transcript-r7-s2.md` (emu-10). Walkthrough: `docs/night-shift/ux-sim/emu/walkthrough.md` (EMU-R7-P3 steps 1–8).
- This is an R7 verification run: each R6-blocked leg is re-tested and judged **opened / still blocked** with endpoint evidence.

## Three-point evidence vs R6

| Leg | R6 state | R7 state (evidence) |
|---|---|---|
| 1. `f.log set <type> <channel>` | Both `2003` and `<#2003>` → generic `❌ Bir şeyler ters gitti` | Name form `f.log set mod mod-log` and `f.log set mesaj mod-log` both succeed ("kanalı başarıyla <#2003> olarak ayarlandı", m13/m27). Id/mention forms now give a proper converter embed (`❌ Geçersiz bilgi` + example), not a crash — expected emu-only limitation per the README converter note. **Opened (HA).** |
| 2. Message edit logging | `act_edit` produced nothing in any configuration (toggle on/off, both channel forms tried) | After `f.log text edit on` + `f.log set mesaj mod-log`, `act_edit` fires the real listener: bot embed with exact old/new message fields (m29, m50). Toggle-off control: no log; toggle-on again: log returns. **Opened (HB H5), with a raw-i18n-key defect (below).** |
| 3. Language reset resurrection | `lang_reset` claimed deletion, contradicted itself, and the preference resurrected on next `f.dil` | In both sessions the reset sticks: reopened panel reads "(server default)", reset button disabled, no contradiction (emu-5 m54/m58; emu-10 m11). **Opened at panel level; the tour's first no-pref open gates instead of falling back (below).** |

Bonus endpoint (HA fake surface): `f.kayit liste` PURGE row now renders "Yetkili: deniz • Hedef: #genel" — in R6 it was `<fixtures.FakeMember object at 0x…>` / `<@2001>`. Session isolation (HB H6) also held: emu-10 activity did not disturb emu-5's locale state or kayit rows.

## N7 — message edit/delete logs

### What I did and why

1. **`f.help`, `f.help log`, `f.log`** — discovery. The log setup panel offers quick setup and a type select; `f.help log set` (later) lists the valid types incl. `mesaj/message` as distinct from `mod`.
2. **`f.log text edit on`, `f.log text delete on`** — both accepted (need the toggles on before any listener can fire).
3. **`f.log set mod mod-log`** — succeeded post-HA (R6: generic error). **`f.log set mod <#2003>` / `2003`** — proper converter error now, not a generic crash.
4. **Edit attempt 1** (post "r7 orijinal mesaj metni ABC123", `act_edit` → "r7 duzenlenmis yeni metin XYZ789") — still **no log message**: the `mod` channel alone does not feed the edit listener.
5. **`f.help log set` → `f.log set text mod-log`** — correctly rejected with the valid-type list; this is how the separate `mesaj` type was found.
6. **`f.log set mesaj mod-log`, then post + edit** ("r7 ucuncu orijinal metin JKL012" → "r7 ucuncu duzenlenmis MNO345") — **log embed produced** with old field = exact old text, new field = exact new text. This is the leg R6 could not open in any configuration.
7. **Delete leg**: posted "r7 silinecek mesaj icerigi DEL456", `f.purge 1`. An accidental click on the cancel button first verified the cancel path (no deletion, kayit still empty). Re-ran with explicit confirm: count-only result embed ("1 mesaj başarıyla silindi"); searching full STATE for DEL456 finds it **only in the original user message** — no bot log embed carries the deleted content despite `text delete on` + `mesaj` channel set. **Delete-content leg: still absent on the purge path.**
8. **`f.kayit liste`** — one readable PURGE row (actor `deniz`, target `#genel`, reason "1 mesaj silindi"); appears after the first confirmed purge (R6's first purge left no row). Edit logs never appear here.
9. **Toggle control**: `f.log text edit off` → edit produces no bot message; `on` again → edit log embed returns (m50). Causality proven from behaviour, both directions.

**N7 result: edit leg OPENED (HB), `log set` OPENED (HA, name form), toggle gating OPENED; delete-content leg STILL BLOCKED on purge; edit embed localized strings broken.** The opened edit embed's title/description/field names render as raw i18n keys (`events.messages.edited_title`, `events.messages.old_message_field`, …) in a TR session — the old/new values are correct, the chrome is not. The log embed also carries no channel tag in STATE, so its destination channel cannot be confirmed from STATE alone.

**NE OLMASINI BEKLERDIM:** Exactly the m29/m50 shape — a #mod-log entry with author, channel, old text and new text in readable localized form, gated by the toggle I control; and for purge, a record containing the deleted message's content (or at least author + content) next to the count. The edit half now exists (minus localization); the delete half still does not.

## N20 — language chain (TR pref + EN guild default; reset resurrection)

### What I did and why

1. **emu-5 (tr session)**: `f.dil` → "Şu an: Türkçe (tercihin) · Sunucu varsayılanı: Türkçe"; `f.tur` full Turkish. `lang_reset` → panel coherently "(sunucu varsayılanı)" with reset button disabled; reopened `f.dil` unchanged — **no resurrection** (R6: resurrected every time). But the next `f.tur` showed the language gate instead of a Turkish-default tour.
2. **emu-10 (en session, informative condition)**: `f.dil` → pref EN / default EN. Clicked `lang_tr` → panel re-renders TR: "Şu an: Türkçe (tercihin) · Sunucu varsayılanı: **English**", and `f.tur` renders the **full Turkish tour**. **TR pref beats EN guild default, in attribution and in output.**
3. **DM**: `f.dil` with `channel_id="dm"` still reports the TR pref against the English server default; `f.ping` in DM works.
4. **Reset in the informative condition**: `lang_reset`, reopen `f.dil` → "Currently: English (server default)", reset disabled. **The R6 resurrection is gone in the exact configuration that exposed it.**
5. **Fallback leg**: first `f.tur` after reset shows the language gate ("Önce dilini seç / Pick your language first") rather than falling back to the EN tour; an immediate second `f.tur` hits the 6 s cooldown. `languagegate:_skip` then opens the tour in English (guild default), and the panel still reads "(server default)" afterwards.
6. **Isolation**: returning to emu-5 after all emu-10 activity — TR-default panel, reset state, and PURGE row all intact.

**N20 result: pref>default VERIFIED; resurrection FIXED (panel level, both sessions, informative condition included); fallback replaced by a gate on first tour open.** The remaining inconsistency: the panel says "server default applies" while `f.tur` asks for a language first — the default only takes effect after Skip (or by picking a language, which sets a pref). A genuine second guild in one session is still not representable (one fake guild per session), so the cross-guild leg remains untestable here by construction.

**NE OLMASINI BEKLERDIM:** The chain I observed in R6 without the R6 defects: TR pref wins over the EN default (✓ now, and in R6), reset falls back to the guild default and stays there on reopen (✓ panel now; the tour gating on first open is the residual wart — I would have expected the EN tour directly, with the gate only for a never-configured user), and the same pref applying across a second guild (not representable in one emu session).

## Remaining friction

- **Raw i18n keys** in the edit-log embed chrome (`events.messages.*`) — values correct, labels unlocalized in TR.
- **Delete content absent**: purge result + kayit show count/reason only; deleted text exists in no log surface reachable from the moderator seat.
- **Log destination untagged**: edit-log embeds carry no `channel_id` in STATE; cannot confirm #mod-log delivery from STATE alone.
- **Gate-after-reset**: panel claims guild default applies; first `f.tur` gates, second hits cooldown; Skip is the way through to the default-language tour.
- **DM language panel** still attributes a "server default" with no guild present (same as R6; harmless but odd).

## Verdict

R6's three blocked legs are **genuinely opened** post-FIX-R6, each with endpoint evidence above: `log set` by name (HA), edit logging gated by `mesaj` channel + toggle (HB H5), and language reset sticking (panel level). What remains blocked or degraded: purge-delete content logging (absent), edit-embed localization (raw keys), and the tour's gate-first fallback after reset.
