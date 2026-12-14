# EMU-GAP-P1: GAP features blind measurement (member role)

Blind run: I knew the bot only from `f.help` / `f.tur` and the command surface in
`SURFACE-tr.md`. No product source read (Commands/, core/, main.py, tests/ untouched).
EMU via HTTP API at 127.0.0.1:8799, member persona. Each acted step is appended to
`docs/night-shift/WALKTHROUGH.md` (English) and committed separately. No push.

Scenarios:
1. Auto-role on join + role menu pick/remove.
2. Someone else's /poll — vote, double-vote attempt, read percentages.
3. Starboard entry — is it understandable how it got there?
4. /invite leaderboard + own invite count.

## Step log

(appended live below)

## Scenario 1 — Join, auto-role, role menu

| Step | Expected | Actual | Result |
|---|---|---|---|
| 1.1 Join surface | Welcome (+ auto-role stated if any) | 1 welcome DM (tur buttons), no guild msg, no role statement | PASS (welcome) |
| 1.2 Auto-role check via /userinfo | Role shown if granted | Roller (0)=N/A, "Standart uye" | PASS-as-observed: no auto-role visible |
| 1.3 Find role menu | Discoverable panel/command | f.help rol: plain not-found; tur/help categories: no role item; f.rolmenu/f.rol-menu -> suggests f.rolesync; no panel in state | FAIL |
| 1.4 Pick a role | Select from menu | Not executable (no menu) | FAIL/blocked-by-absence |
| 1.5 Remove role | Toggle off | Not executable | FAIL/blocked-by-absence |

Friction: suggestion engine steers a role-menu seeker to `rolesync` (a sync utility),
and the plain `f.help rol` error gives no pointer. SURFACE-tr setup panel describes
role menus ("Rol Menuleri ve Oto-Rol Kurulumu", oto-rol kapali in fixture), but the
member-facing published panel is absent in this emu guild state.

## Scenario 2 — Poll: vote, double vote, percentages

No pre-seeded poll existed, so as a member I opened one myself (also tests member
poll creation). Adaptation noted; the scenario's "someone opened" leg is absent here.

| Step | Expected | Actual | Result |
|---|---|---|---|
| 2.0 Find existing poll | Poll greeting/vote buttons in transcript | `f.poll list`: "Aktif Anket Yok" | FAIL (no seeded poll) |
| 2.1 Open poll (member) | Poll posted with options | Posted, %0 bars, "uye basina tek oy", Cancel button | PASS |
| 2.2 Vote | Vote counted, % updates | "Gecersiz Anket / Bu anket kapali" on every option/form (with/without message_id, 1h, 72saat) while poll list says ACTIVE, 0 votes | FAIL |
| 2.3 Double vote | Rejected / single vote kept | Blocked: first vote never lands | FAIL/blocked |
| 2.4 Read percentages | % per option | Readable at creation (%0) and in end-results embed (%0/%0) | PASS (read-only) |
| 2.5 End poll | Usage hint if malformed; results if ended | `f.poll end` -> exact usage; `f.poll end 99053` -> results embed | PASS |

Likely cause (surface-level, not source-verified): poll expiry timestamps render
~7h in the past vs the real clock, so the vote handler sees "closed" while the
stored active flag (used by list) still says active. Duration format is nowhere
exampled in `f.help poll`.

## Scenario 3 — Starboard entry

| Step | Expected | Actual | Result |
|---|---|---|---|
| 3.1 Find a starboard entry | Starred message in a #starboard-like channel | No starboard channel; no starred entry in state | N/A (conditional leg, absent) |
| 3.2 Create one (reaction) | ⭐ reaction moves message to starboard | Reaction act is a no-op in emu | FAIL/blocked |
| 3.3 Understand mechanism | Member-readable explanation | `f.help starboard` = "Starboard settings (Manage Server)." only; `f.starboard` -> clear TR permission denial naming "Yildiz panosu" | FAIL (discoverability), PASS (denial text) |

Answer to "nasil oldugunu anladin mi?": No — from member surfaces the only facts are
that it exists, is admin-configured, and (from the denial) is called "Yildiz panosu".
Emoji, threshold and target channel are not discoverable without Manage Server.

## Scenario 4 — Invite leaderboard + own count

| Step | Expected | Actual | Result |
|---|---|---|---|
| 4.1 `f.invite` (bare) | Leaderboard or pointer | Usage embed: points to `/invite leaderboard` + `/invite count`, states first-join-only counting rule | PASS |
| 4.2 `f.invite leaderboard` | Leaderboard | Clean empty state: "• Henüz Davet Yok — Bu sunucuda henüz geçerli bir davet kaydedilmedi." | PASS |
| 4.3 Own count (`f.invite count`) | "Your count: 0" | Generic error "❌ Bir şeyler ters gitti … daha sonra tekrar deneyin" (+ help pointer/button) | FAIL |
| 4.4 Count with member arg | Count for that member | `alex` -> same generic error; `<@1003>` self-mention -> "Üye bulunamadı"; typed `/invite count` -> silence | FAIL |

The wrapper error is polite (help pointer, example button, cooldown respected on
retry), but the advertised own-count form crashing is a hard surface bug: a member
following the bot's own instructions cannot read their invite count at all.

## General score table

Scored steps exclude the conditional starboard-entry step (3.1, absent fixture).

| Scenario | Steps scored | Passed | Notes |
|---|---|---|---|
| S1 join/auto-role/role menu | 5 | 2 | welcome + no-auto-role observed; menu absent |
| S2 poll | 6 | 3 | open/read-%/end pass; vote + double-vote + seeded poll fail |
| S3 starboard | 2 (+1 N/A) | 0 | no entry/channel; mechanism undiscoverable from member side |
| S4 invite | 4 | 2 | usage + empty leaderboard pass; own count crashes |
| **Total** | **17** | **7 (41%)** | |

## Top 5 friction points

1. **Poll voting is impossible on this surface.** Every vote answers "Bu anket
   kapalı" while `f.poll list` shows the same poll active; expiry renders in the
   past. Single/double-vote behaviour is therefore unverifiable here.
2. **`f.invite count` (advertised own-count form) errors generically.** The bot's
   own usage embed sends members to exactly this form.
3. **Role menus have no member-facing surface here.** No auto-role, no published
   panel, no discoverable command; guesses are steered to `f.rolesync`.
4. **Fixture legs missing:** no pre-opened poll and no starboard entry/channel in
   the member session, so two scenario openings ("someone opened…", "a fallen
   message…") cannot be run as written; the member must improvise.
5. **Undiscoverable formats/terms:** poll duration format is exampled nowhere
   (`72saat` became question text); starboard is "Starboard settings" in help but
   "Yıldız panosu" in the denial, with no member explanation of emoji/threshold;
   typed slash forms answer inconsistently (silence vs dispatch).

## Method note

Blind rules kept: no Commands/, core/, main.py or tests/ read. Sources were
SURFACE-tr.md, this run's emu state/transcripts, and prior emu-runs report patterns.
Each step was appended to `docs/night-shift/WALKTHROUGH.md` before its commit.
No push performed.
