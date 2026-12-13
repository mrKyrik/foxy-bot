# Slash Command Grouping — Master Plan (Final)

Date: 2026-12-12 · Status: APPROVED (GRUP-1..6 + user corrections), implementation will be done on the FINAL-5 track.

## Total

| Area | Before | After |
|---|---|---|
| Moderation + AutoMod + permissions | 27 | 11 |
| Economy + giveaway | 31 | 12 |
| Leveling + special voice | 6 | 4 |
| Fun + NSFW + utils | 43 | 19 |
| Ticket + form + forum + suggestion | 7 | 4 |
| Owner + setup + role + help/tour | 8 | 5 |
| **Total top-level slash slots** | **122** | **55** |

Gain: −67 slots. 22 commands overflowing to guilds can return to global; 45 slots of headroom remain.

## User corrections (incorporated into the final plan)

1. The `/ceza` proposal was dropped: the `/ban` group (ban, unban, softban) + the `/timeout` group (timeout, untimeout). Moderation 27→11.
2. `/help` and `/tur` opened to slash (+2 slots): the existing help panel and f.tur (Commands/onboarding.py) with their slash counterparts.
3. Rejected proposals: keeping prefix aliases (left out of scope), leaving direct commands from /etkilesimden (rejected).

## Design principle

- FREQUENT actions work by filling parameters directly (no panel tour).
- RARE settings open under a single root via panel/embed.
- No leaf command is deleted; top-level roots merge.

## Documents

- moderasyon-automod.md — GRUP-1
- ekonomi-giveaway.md — GRUP-2
- leveling-ses.md — GRUP-3
- fun-nsfw-utils.md — GRUP-4
- ticket-form-forum-oneri.md — GRUP-5
- owner-setup-rol.md — GRUP-6
