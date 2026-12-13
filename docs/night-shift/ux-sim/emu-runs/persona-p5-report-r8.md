# EMU-R8-P5 Report — Giveaway + Suggestion Chain Verification (N16/N18, full loop)

- Persona: **p5 "etkinlik"** (Etkinlik role), locale `tr`, session `emu-1`
  — opened over HTTP with **both seed flags in the same session**
  (`giveaway_grant=true`, `suggest_channel=true`).
- Admin proxy: **p2 "mayasem"** session `emu-2`, explicitly labelled
  `[vekil p2]` everywhere below (status change only; p5 has no owner
  authority for `suggest approve`, see A11).
- Server: live emulator over HTTP (`127.0.0.1:8807`, started from the
  repo root after `git merge main` fast-forward to `91665bf`).
  Method: `client.py` against the live server; reaction acts sent as
  raw `{"type":"reaction", ...}` payloads (the client has no reaction
  helper). One failed driver attempt (driver-side regex/announcement
  mix-up, not product) was discarded and re-run from a fresh server;
  the transcripts below are the clean re-run. No `act hatasi` in
  either transcript.
- Raw records: `persona-p5-transcript-r8-sessionA.md` (p5) and
  `persona-p5-transcript-r8-sessionB-vekil-p2.md` (proxy).
  27 machine-checked assertions, all green.

## Pre-condition fix found by this run (HTTP seed-flag plumbing)

The engine accepted `giveaway_grant` / `suggest_channel` at
`create_session`, but the HTTP layer dropped them: `server.py`
ignored every flag in the POST body and `client.py` could not send
any. "Open the session with the README seed flags" was therefore
impossible over the documented HTTP loop. Fixed in this branch
(step1 RED pins, step2 fix):

- `emu/server.py`: forwards `moderator_grant` (default on),
  `automod_grant`, `giveaway_grant`, `suggest_channel`,
  `hidden_channel`, `forum_channel` from the POST body (engine
  defaults when omitted).
- `emu/client.py`: `create_session(..., giveaway_grant=None, ...)`
  on both `EmuClient` and the module-level helper; explicitly passed
  flags are sent as bools, omitted flags keep the legacy exact body.
- `emu/README.md`: flags documented in the session contract.
- Pins: `test_seed_flags_forwarded_only_when_given` (client) and
  `test_r8p5_http_seed_flags_open_both_chains` (raw HTTP: granted p5
  start opens, member suggest submits, same session).

## Summary verdict

| Leg | p5 own session (emu-1) | [vekil p2] session (emu-2) |
|---|---|---|
| `help giveaway` discovery | ✅ full subcommand set visible (start/edit/end/reroll/list) | — |
| `giveaway list` baseline | ✅ "Aktif Çekiliş Yok" | — |
| `giveaway start` with grant | ✅ announcement card + "Çekiliş Başlatıldı" (record `99004`) | — |
| Join reaction 🎉 | ✅ recorded on the announcement (etkinlik, `<@1006>`) | — |
| `giveaway edit` before end | ✅ prize/duration/winners applied (see below) | — |
| `giveaway end` winner announcement | ✅ visible content message + card edited to ended | — |
| `giveaway reroll` | ✅ announcement visible (sole-entrant caveat below) | — |
| Suggestion submit (N18) | ✅ card #1 published, status "İnceleme Bekliyor" | ✅ (own chain, see DM caveat) |
| Vote 👍 | ✅ reaction recorded on the card | ✅ reaction recorded |
| Status change | ❌ p5: "Yetki reddedildi" (owner gate, expected) | ✅ approve applied, card edited |
| Author DM | — (status never changed in session A) | ✅ "💡 Öneri Durumun Güncellendi" with `channel_id="dm"` |

## N16/DEC-D2/D3 — giveaway chain (session A, steps A1–A8)

| # | Step | Expected | Observed |
|---|---|---|---|
| A1 | `f.help giveaway` | granted persona sees manage subcommands | ✅ start/edit/end/list/reroll all listed (R7 showed only `list`) |
| A2 | `f.giveaway list` | honest empty baseline | ✅ "🎊 Aktif Çekiliş Yok" |
| A3 | `f.giveaway start 10m R8P5PrizeMain` | grant opens start; announcement + confirmation with stored message id | ✅ "🎊 YENİ ÇEKİLİŞ!" card (Süre 10 dk, Ev Sahibi `<@1006>`, Ödül R8P5PrizeMain) + "✅ Çekiliş Başlatıldı", Mesaj ID `99004`. No denial anywhere |
| A4 | 🎉 reaction on announcement `m7` | participation recorded | ✅ STATE `reactions`: `{🎉, etkinlik, 1006}`. Note: the live card shows no participant counter (unchanged product behaviour; count appears on the ended card) |
| A5 | `f.giveaway edit 99004 20m 2 R8P5PrizeEdited` (before end) | prize + total duration + winner count updated atomically, card re-rendered | ✅ "✅ Çekiliş Güncellendi"; the announcement card itself now reads Ödül **R8P5PrizeEdited**, Kazanan sayısı **2**, Süre **20 dk**, new end timestamp — in place (same STATE row) |
| A6 | `f.giveaway list` | edited record visible | ✅ "#1 • R8P5PrizeEdited … Kazanan 2" |
| A7 | `f.giveaway end 99004` | winner announcement actually visible; card moves to ended state; confirmation honest | ✅ content message "🎉 Tebrikler `<@1006>`! **R8P5PrizeEdited** çekilişini kazandınız!"; the announcement card was edited to "🎊 ÇEKİLİŞ SONA ERDİ" with Kazanan(lar) `<@1006>` and Katılımcı Sayısı 1; "✅ Çekiliş Bitirildi … kazanan açıklandı" |
| A8 | `f.giveaway reroll 99004` | new winner announced | ✅ visible: "🎉 **YENİDEN ÇEKİM!** **R8P5PrizeEdited** ödülünün yeni sahibi `<@1006>`! Tebrikler!" + "✅ Yeniden Çekildi" embed. Caveat: `<@1006>` is the **only entrant** (one persona per emu session can react on that card), and product reroll draws `random.choice` over all entrants without excluding prior winners — so the "new" winner is necessarily the same user here. The announcement surface itself is proven; a distinct-winner draw needs ≥2 entrants, which a single emu session cannot produce |

R7's three blockers on this chain (grant closed on every surface,
message-fetch wall on edit/reroll, invisible winner announcement)
are all gone over the live HTTP loop.

## N18 — suggestion chain (session A steps A9–A11, session B labelled proxy)

| # | Step | Expected | Observed |
|---|---|---|---|
| A9 | `f.suggest R8P5 topluluk film gecesi her hafta olsun` (p5, same session as the giveaway — seeded channel) | member submits without an admin-configured board | ✅ "✅ Öneriniz Gönderildi", "Öneri #1 `<#2001>` kanalında yayınlandı"; card "💡 Öneri #1 … Durum 🕐 İnceleme Bekliyor … Oylama 👍 destekliyorum • 👎 desteklemiyorum" (no "Kanal Ayarlanmamış") |
| A10 | 👍 reaction on card `m20` | vote recorded | ✅ STATE `reactions`: `{👍, etkinlik, 1006}`. Note: like participation, the card text carries no live tally (product behaviour; Discord reaction count is the tally) |
| A11 | `f.suggest approve 1 R8P5 p5 kabul denemesi` (as p5) | owner-gated: p5 (Etkinlik role, manage_guild only) should be denied honestly | ✅ denial exactly as designed: "❌ Yetki reddedildi … Bu komut sadece yöneticiler veya panelden atanmış özel yetkili roller…"; card unchanged, still "İnceleme Bekliyor". No status was changed by p5 |
| B1 | **[vekil p2]** `f.suggest channel genel` | proxy configures board in its own session | ✅ "✅ Öneri Kanalı Ayarlandı" `<#2001>` |
| B2 | **[vekil p2]** `f.oneri R8P5 vekil zinciri onerisi` | suggestion card published | ✅ "Öneriniz Gönderildi", card #1 in the proxy session |
| B3 | **[vekil p2]** 👍 reaction on card | vote recorded | ✅ `{👍, mayasem, 1001}` |
| B4 | **[vekil p2]** `f.suggest approve 1 R8P5 vekil kabul sebebi` | status change applies, card edited in place, success embed | ✅ card now "Durum ✅ Onaylandı / Yetkili Notu R8P5 vekil kabul sebebi" (same STATE row edited); "✅ Öneri Durumu Güncellendi", Yetkili `<@1001>`. No "Öneri Mesajına Ulaşılamadı" |
| B5 | author DM after status change | DM visible **as a DM-channel message** in the author's session | ✅ STATE message `m8` carries `channel_id="dm"`, `channel_name="DM — Kumiho"`, title "💡 Öneri Durumun Güncellendi", body "Önerin #1 artık **✅ Onaylandı** olarak işaretlendi", fields Öneri No #1 / Durum / Yetkili Notu |

DM caveat (isolation, not a product defect): sessions own separate
FakeDBs (FIX-R6-HB), so the proxy session cannot see session A's
suggestion #1 — the B chain re-submitted under the proxy author
(mayasem), and B5 proves the DM reaches that author tagged as DM.
A cross-session "proxy approves p5's suggestion and p5 receives the
DM in session A" proof is impossible by construction in emu; on
real Discord both personas share one guild DB, so the same code
path delivers the DM to the original author. Within-session
behaviour (submit → vote → status → DM-tagged delivery) is fully
proven by A9–A11 + B1–B5 read together, with the proxy boundary
explicitly labelled.

## Observations (not failures)

1. Prefix `giveaway start` has no winners-count argument (prize is a
   rest keyword; `start 10m Prize 1` makes the prize
   `"Prize 1"`). Winners count is settable via slash options or
   `giveaway edit` afterwards. Existing product behaviour, unchanged.
2. Live participation/vote reactions are recorded but not rendered
   as counters on the announcement/suggestion cards; the ended
   giveaway card does show "Katılımcı Sayısı".
3. Reroll does not exclude previous winners (product choice).

## Verification

- Live HTTP run: 27/27 driver assertions green, 0 `act hatasi` in
  either transcript; giveaway store records for `R8P5Prize*` purged
  after the run.
- Targeted suites:
  `pytest tests/test_ux_emulator_client.py tests/test_ux_emulator.py
  tests/test_giveaway_grant.py tests/test_giveaway_edit.py
  tests/test_giveaway_end_honest.py tests/test_giveaway_panel.py
  tests/test_suggestions_update_status.py -q` → **193 passed**.
- Hermetic env note: the default `python` on this host has no
  pytest; runs used the hermes venv python (3622db9e).
