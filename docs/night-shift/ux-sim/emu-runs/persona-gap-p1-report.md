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
