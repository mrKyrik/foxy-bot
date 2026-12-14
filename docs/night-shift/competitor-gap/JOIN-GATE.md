# Join Gate — Settings and Setup Flow (GAP-2, first slice)

Join gate filters new members at join time (GAP-REPORT G3). This is the
*filter* slice only: account age, default avatar, name patterns, and
join-spike auto-pause. Captcha / verify-button (G2) is a later slice and
is deliberately not part of this flow.

## What happens on a join

1. The members listener (`Events/members.py`, `on_member_join`) runs the
   gate first, before saved-role restore. The onboarding listener peeks
   at the same decision read-only, so a blocked member never receives
   the welcome message.
2. Bots are never gated. A disabled gate, a missing settings row, or
   any settings-read failure fails **open**: the join proceeds exactly
   as it did before this feature existed.
3. Active filters (each independent, all default off):
   - **Account age** — accounts younger than `min_account_age_days`
     (0 = off) are blocked.
   - **Default avatar** — accounts still on Discord's default avatar
     are blocked when the filter is on.
   - **Name patterns** — the member's username / display name is
     checked against admin regexes plus built-in advertising patterns
     (invite links, raw URLs, "free nitro"-style lures) that apply
     whenever the gate is enabled. Invalid stored regexes are ignored,
     never blocking by themselves.
   - **Join spike** — when `spike_threshold` joins arrive within
     `spike_window_seconds`, a pause starts (`spike_pause_seconds`):
     the triggering join and every join during the pause are blocked.
     The pause deadline is persisted, so it survives bot restarts; the
     in-memory counter restarts, which is safe (it can only delay the
     next pause, never admit during an active one).
4. Blocked-join action (guild setting, default **hold**):
   - `hold` — the member stays, a hold row is recorded for moderator
     review, and the optional hold (quarantine) role is applied when
     configured (other non-`@everyone` roles are removed first).
     Release with `/joingate release`.
   - `kick` — the member is kicked with a localized reason. A failed
     kick falls back to hold + log, never to silent admission.
5. Every rejection writes a mod-log record: an `admin_events` row
   (`JOIN_GATE_HOLD` / `JOIN_GATE_KICK`, plus one `JOIN_GATE_SPIKE`
   when a pause starts) and, when a mod-log channel is configured in
   log settings, an embed in that channel with the reasons.

## Setup flow (admin)

All settings live behind the ephemeral, owner-checked `/joingate`
hybrid group (prefix `f.joingate ...` works too). Nothing is enabled
until an admin turns it on.

| Step | Command | Effect |
|---|---|---|
| 1 | `/joingate status` | Shows every current setting (also the group root with no subcommand). |
| 2 | `/joingate enable` / `/joingate disable` | Master switch. Default off. |
| 3 | `/joingate age days:<n>` | Minimum account age in days; `0` disables the filter. |
| 4 | `/joingate avatar action:<Enable\|Disable>` | Block default-avatar accounts. |
| 5 | `/joingate pattern action:<Add\|Remove\|List> pattern:<regex>` | Manage custom name patterns (max 20, validated as regex). |
| 6 | `/joingate action value:<Hold\|Kick>` | What happens to a blocked join. Default `hold`. |
| 7 | `/joingate holdrole role:<role>` | Optional quarantine role for held members; omit the role to clear it. |
| 8 | `/joingate spike action:<Enable\|Disable> threshold:<n> window:<sec> pause:<sec>` | Join-spike protection (defaults: 5 joins / 60 s → 300 s pause). |
| 9 | `/joingate holds` | Lists members currently held for review. |
| 10 | `/joingate release member:<member>` | Releases a held member (removes hold row + quarantine role, logs `JOIN_GATE_RELEASE`). |

Recommended first setup for a public server: enable the gate, set
`/joingate age days:7`, turn the avatar filter on, leave the action on
`hold`, and enable spike protection with the defaults. Held members
then appear in the mod log for a human decision instead of being
silently kicked.

## Storage

- `join_gate_settings` (one row per guild): master switch, thresholds,
  JSON name-pattern list, action, spike numbers, hold role, and the
  persisted `paused_until_epoch`.
- `join_gate_holds` (one row per held member): username snapshot,
  reason codes as localized text, creation epoch.

Both tables are created idempotently at startup by
`Database._ensure_join_gate_tables` (same pattern as
`welcome_settings`); if creation fails the gate fails open and joins
are unaffected. The setup-panel registry (`/setup`) is untouched in
this slice — `/joingate` is the settings surface, mirroring `/automod`.
