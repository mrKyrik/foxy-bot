# EMU-R7-P2 — Server Owner, verification round (N6: panel grant flow)

Persona: `p2` (mayasem, server owner). Zero-information rule honoured: at
session open I knew only `f.help` and `f.tur`; no product source was read
(Commands/, core/, main.py, tests/ untouched). Everything below was
discovered from `f.help`, the live panels, and STATE via
`docs/night-shift/ux-sim/emu/client.py` against `127.0.0.1:8799`.
Precondition: `git merge main` fast-forwarded this worktree to `18bcdb2`
(FIX-R6-HA/HB/HC present). 27 acts across 4 sessions: owner `p2` (emu-1),
moderator-before `p3` (emu-3), moderator-after-new-session `p3` (emu-7),
member contrast `p1` (emu-8). Full turn records:
`persona-p2-transcript-r7.md`. Per-step English walkthrough in
`docs/night-shift/WALKTHROUGH.md` ("EMU-R7-P2" section, commits
5d85f03..a2addd0, one per step group). No push.

## Step rationale (what I chose and why)

| # | Act (session) | Why this, why now |
|---|---------------|-------------------|
| 1 | `f.help` (owner) | Only allowed starting surface; get the map first. |
| 2 | select help category "Yetkilendirme" (owner) | Panel/permission commands live there; browsing beats guessing names. |
| 3 | `f.help panel-yetki` (owner) | N6 needs the panel-grant surface; learn its subcommands before acting. |
| 4 | `f.help panel-permission add` (owner) | Exact signature `<hedef> [seviye=read]` and who may use it. |
| 5 | `f.panel-yetki` bare (owner) | The live panel's own usage example is safer than an invented syntax. |
| 6 | `f.panel-yetki list` (owner) | Before-state: prove nothing was pre-configured. |
| 7 | `f.help purge` (owner) | The scenario's second half is the purge panel; learn its documented form. |
| 8 | `f.help modpanel` (owner) | Purge is also a button inside modpanel; that button is the "purge panel" leg. |
| 9 | new `p3` session (emu-3) + `f.help purge` | Moderator-before baseline must exist before any grant, or causality is unknowable. |
| 10 | bare `f.purge` (mod-before) | Does the moderator reach purge at all before the grant? |
| 11 | `f.modpanel` (mod-before) | Same question for the panel entry the scenario actually names. |
| 12 | click `modpanel:purge` (mod-before) | Baseline endpoint: modal opens or not, pre-grant. |
| 13 | `f.panel-permission add @Moderatör read` (owner) | First grant attempt in exactly the form the panel itself exemplified (step 5). |
| 14 | `f.panel-permission add Moderatör read` (owner) | Step 13 named the accepted target types; plain role name is the next form. |
| 15 | `f.panel-yetki list` (owner) | Did the grant persist? (Read-back is endpoint 2 of the grant leg.) |
| 16 | `f.panel-yetki list` (mod-before session) | Can a moderator session even read the owner's grant row back? |
| 17 | new `p3` session (emu-7, after grant) + `f.modpanel` | Scenario requires a moderator-eyed check in a new session after granting. |
| 18 | click `modpanel:purge` (mod-after) | The scenario's second half: purge panel opens as moderator, post-grant. |
| 19 | submit purge modal amount=2 (mod-after) | Opening is not enough; reach the confirmation step to prove the flow is live. |
| 20 | new `p1` (emu-8) + `f.modpanel` | Contrast: an ungranted member must be denied, or the gate proves nothing. |
| 21 | click `modconfirm:purge:cancel` (mod-after) | Abort the destructive confirmation; deletion was never the scenario's point. |
| 22 | `f.help panel-permission remove` (owner) | Learn the remove signature before tearing down my own grant. |
| 23 | `f.panel-permission remove Moderatör` (owner) | Lifecycle proof: the grant I created can be revoked by name. |
| 24 | `f.panel-yetki list` (owner) | Revocation read-back: back to the clean baseline. |
| 25 | `f.panel-permission add Moderatör read` (owner) | Re-grant so the scenario ends in the granted state it set out to create. |
| 26 | `f.panel-yetki list` (owner) | Final read-back of the re-grant. |
| 27 | slash `/yetki panel-liste` (owner) | Third surface reading the same row (R6's slash attempt failed outright). |

## N6 — Owner grants the moderator role a special panel permission, then verifies

**Verdict: PARTIAL — the panel-grant leg is fully unblocked by FIX-R6-HA
(three endpoints verified); the purge opening is verified as moderator in a
new post-grant session, but it is NOT causally attributable to this panel
grant in emu (it already opened pre-grant, and H6 per-session DBs keep the
grant row inside the owner session).**

### Endpoint 1 — grant confirmation (step 14, was blocked in R6)

R6: all four grant forms (`@Moderatör`, `Moderatör`, `<@&4002>`, slash)
failed with the identical generic "❌ Something went wrong" embed.

R7:
- Step 13 (`@Moderatör`, the panel's own example): now a *specific*
  converter error — "❌ Geçersiz bilgi … `hedef` argümanı şunlardan biri
  olmalıdır: `Role`, `Member`, `User`" plus an example-usage button.
  Improvement over R6's generic embed even where it still fails; the
  `@name`/mention forms remain the documented emu snowflake boundary
  (README FIX-R6-HA note), not a product bug.
- Step 14 (role **name** `Moderatör`): **success** — "🛡️ Panel Yetkisi
  Verildi", `<@&4002>` defined at level `Okuma (Read)`. This is the exact
  leg FIX-R6-HA rebuilt (guild `_roles` surface) and its HA pins claimed;
  now proven end-to-end through the live server, not just unit pins.

### Endpoint 2 — grant read-back, revoke, re-grant (steps 15, 23–26)

- Step 15 list: "🛡️ Web Paneli Yetkileri — Yetki: Read = <@4002>".
- Step 23 remove by name: "🗑️ Panel Yetkisi Kaldırıldı".
- Step 24 list: back to the clean baseline sentence.
- Steps 25–26 re-add + list: row present again. Full add→list→remove→list→
  re-add→list lifecycle, all by role name, all in the owner session.

### Endpoint 3 — slash surface reads the same row (step 27)

Slash `/yetki panel-liste` returned the identical grant row. (R6 attempted
the slash *grant* and got the generic error; in R7 the name-form prefix
grant persisted and the slash list reads it.)

### Moderator purge leg — observed opening, causality not provable here

- Pre-grant (emu-3, created before any grant): bare `f.purge` returned its
  usage embed (step 10), `f.modpanel` opened (step 11), and
  `modpanel:purge` opened the "Mesajları Temizle" modal (step 12). The
  moderator persona already carries seeded special-role grants, so the
  purge panel was reachable before the panel grant existed.
- Post-grant (emu-7, new session created after step 14): `f.modpanel`
  opened (step 17), `modpanel:purge` opened the same modal (step 18),
  submitting amount=2 reached the irreversible-action confirmation naming
  channel `<#2001>` (step 19), and cancelling aborted cleanly (step 21).
- Member contrast (emu-8): `f.modpanel` denied with "ozel role sahip
  degilsiniz" guidance (step 20) — the gate works; the moderator passes it
  on seeded grants, panel grant or not.
- Causality blocker: step 16 shows a moderator session cannot even list
  panel grants ("Yetki reddedildi" — admin-gated), and under H6 each
  session owns its own FakeDB, so the owner's grant row (steps 14–15)
  exists only in emu-1's database. The post-grant purge opening in emu-7
  therefore cannot be credited to the panel grant from emu evidence. On
  real Discord there is one database, so the row persists across users;
  this residual is an emu-isolation property, documented honestly rather
  than papered over.

### Minor surface wart

The list render shows the role as `<@4002>` (user-mention shape) while the
grant/remove confirmations correctly use `<@&4002>` (role-mention shape).
Cosmetic; the underlying row is the same role (4002).

### NE OLMASINI BEKLERDIM

A successful grant answering with a confirmation naming role + level +
actor (got role + level; actor not named), a follow-up list showing the
role (got it, with the `<@4002>` mention-shape wart). For the scenario's
second half I expected: moderator denied purge before the grant, then —
after my panel grant — the purge panel opening in a moderator session,
with the denial and the success attributable to the one grant row.
Instead the moderator opened purge before the grant (seeded grants) and
my grant row is invisible to every moderator session (H6 isolation +
admin-gated list). What I did get, and what R6 could not produce at all:
a working, readable, revocable panel grant by role name — the R6-blocked
leg is genuinely open. The remaining gap is emu's cross-session evidence
model (and the seeded moderator grants masking the before-state), not a
demonstrated product failure: no grant attempt failed generically, no
error hid its cause, and nothing silently persisted or vanished.

## R6 → R7 delta for N6

| Leg | R6 | R7 |
|-----|----|----|
| Grant by role name | generic ❌, nothing persisted | ✅ confirmation + list row |
| Grant error quality | "Something went wrong" for every form | specific converter error naming accepted types |
| Grant read-back | n/a (no grant) | ✅ list / remove / re-add lifecycle |
| Slash surface | ❌ generic error | ✅ slash list reads the row |
| Moderator purge post-grant | unreachable (no grant) | ✅ panel + modal + confirm reached in new mod session |
| Causal attribution grant→purge | impossible | still not provable (seeded grants + H6 isolation) |
