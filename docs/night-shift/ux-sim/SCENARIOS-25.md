# UX Scenario Set — 25 Scenarios (for emu tours)

Total: **5 silly/edge + 5 administration + 15 daily life = 25.**
In each scenario the persona starts with zero knowledge; the only known things are `f.help` and `f.tur`.
At the end of the scenario the persona also writes **what they expected to happen** (expected behavior evidence).

## A) Silly / edge cases (S1–S5)

| ID | Scenario | Persona | Measured |
|---|---|---|---|
| S1 | User tries to talk to the bot **via DM**: writes `f.help` | P1 | How many times is the guild-only error printed in DM? Expected: a single message + "Sunucuna ekle" invite button |
| S2 | Tries `f.tur`, `f.ping`, `f.daily` in DM | P1/P4 | Which commands are silent, which spam errors, which work in DM? |
| S3 | Unknown/typo commands: `f.blabla`, `f.hepl`, `f.rankk` | P1 | Does a suggestion ("bunu mu demek istediniz") appear, does it steer to the right command? |
| S4 | Mentions the bot and writes a question ("merhaba bot nasılsın"), tries a command without prefix | P1 | Silence, helpful answer, or spam? |
| S5 | Edits a message (edit) to fix the command / sends the command by replying (reply) | P3/P5 | Does the command run again on edit (double-processing risk)? Does the reply context confuse the bot? |

## B) Administration events (Y1–Y5)

| ID | Scenario | Persona | Measured |
|---|---|---|---|
| Y1 | Admin wants to delete the **20 messages after** a specific message (doesn't know how many messages there are) | P3 | Is there a "O mesajdan itibaren sil" path, how does the purge panel let them find the amount? |
| Y2 | Moderator issues a warning, realizes it was a mistake and tries **Geri Al**; then sees the member's warning history | P3 | Does the warn undo flow really close? |
| Y3 | Server owner sets up the log system with quick setup, then changes a log channel | P2 | Setup completion, channel-change path, "kaydedildi" confirmation |
| Y4 | Unauthorized member tries to open the moderation panel | P2/P4 | Does the error message steer to the right path (who is authorized, what to do)? |
| Y5 | Administrator wants to see a member's **entire record** (warnings + action history, including "bu hafta") from a single place | P3 | Record list, period filter, empty-state text |

## C) Daily life (G1–G15)

| ID | Scenario | Persona | Measured |
|---|---|---|---|
| G1 | New member completes the tour from start to finish | P1 | Does the tour flow get stuck, is "sonraki/bitir" understood? |
| G2 | Sees a friend's **level-up card**; realizes there is no personal card like theirs, finds and edits their own rank card (color/name) | P1 | Discovery path: where did they find the card, how did they open the edit panel? |
| G3 | Earns their first money: takes daily, checks balance, buys an item from the shop | P1/P5 | Economy entry flow, balance/credit distinction, purchase confirmation |
| G4 | Sends money to a friend (`/pay`); gets an error for the wrong amount and fixes it | P1 | Does the error message show the fix, is there a confirmation step? |
| G5 | Creates a **voice room** for the first time and tries all its features: locking, name, inviting/removing users, ownership | P5 | Room setup panel discovery, feature findability |
| G6 | Joins a giveaway (reacts), sees the winner announcement when the giveaway ends | P5 | Entry path, comprehensibility of the result message |
| G7 | Opens a support ticket, waits for a reply, closes the ticket | P2/P5 | Ticket panel discovery, closing flow |
| G8 | Fills in an application form, sees the result (approval/rejection) | P1/P5 | Form modal field guidance, result notification |
| G9 | Submits a suggestion, follows its status (approval/acceptance/rejection) | P5 | Suggestion flow, status query path |
| G10 | Looks at profile and member info with `avatar`/`banner`/`userinfo` | P1 | Command discovery (finding it in the help list), output comprehensibility |
| G11 | Plays games with fun commands: dice, rock-paper-scissors (with a friend), trivia | P1/P5 | Game flows, error handling (missing argument) |
| G12 | Changes their language: `/language` TR → EN → TR; verifies at each step whether the reply language changes | P4/P2 | Language selection flow, confirmation language, reversibility |
| G13 | Writes the wrong command, follows the suggestion and finds the right command (typo recovery) | P1 | The successful version of S3: how many steps from suggestion to target? |
| G14 | Spends time in a voice channel, earns XP, sees that a **level reward role arrived** | P5 | XP gain notification, reward role noticeability |
| G15 | Compares their own statistics: economy profile + XP and voice leaderboards | P1 | Findability of the `leaderboard xp` / `voice` distinction |

## Persona mapping (suggested)

- **P1 Acemi Üye:** G1, G2, G10, G13, S1, S3, S4
- **P2 Sunucu Sahibi:** Y3, Y4, G7, G12
- **P3 Moderatör:** Y1, Y2, Y5, S5
- **P4 English Admin:** G12 (EN flow), Y4 (EN variation), G1 (EN tour)
- **P5 Etkinlik Yöneticisi:** G3–G9, G14, S5

Total work to run: 25 scenarios; each persona takes on ~7 scenarios, overlaps (G12) are deliberately run in two languages.
