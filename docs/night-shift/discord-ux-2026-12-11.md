# In-Discord Bot Usage — Efficiency and Understandability Research

**Date + Time:** 2026-12-11 09:16 (Asia/Istanbul)
**Branch:** `night/discord-ux` (no merge to main, no push)
**Scope:** `Commands/`, `Events/`, `core/embed.py`, interactive panels (button/select/modal), `f.` prefix command flows.

## Method

1. Slice-by-slice inventory with three parallel sub-agents: (A) `Commands/administration/*`, `automod`, `tickets`, `giveaways`, `forms`, `suggestions`, `forums`; (B) `economy`, `leveling`, `fun`, `nsfw`, `utils`, `owner`, `private_voice`, `role_sync`; (C) `core/*`, `main.py`, `Events/*`.
2. Each finding was re-verified with file:line in the main session; for fixes to be applied, command registration / callers / string-dispatch impact analysis was additionally extracted via grep.
3. Rules were preserved: no new slash command added, `f.` prefix + existing helpers used, the first-line `defer()` pattern applied in interaction callbacks. (Note: pre-existing slash/app-commands in the codebase — e.g. form and permission commands — were not deleted in this task; no new slash commands were added.)

## Command/panel surface (summary)

| Area | Typical flow (steps) | Error behavior (general) | Note |
|---|---|---|---|
| `f.setup` panel tree | dropdown → sub-panel → save (2+) | Save buttons disabled until selection complete (good pattern); no confirmation on resets | Wizard steps long but headed |
| Mod prefix (`kick/ban/timeout/purge/...`) + `f.modpanel` | 1 step / panel 2–3 steps | Red error embeds; some API errors go to the user raw as `{e}` | Nuke/Lock single-click, no confirmation |
| Ticket panel | button → modal reason (2) → close confirmation (3) | Max 3 active tickets; no defer in modal (fixed) | Close confirmation is public to everyone + no permission check (see finding 7) |
| Forms (`f.form` + wizard) | setup wizard 5 steps / parameterized command 1 step | Parameter-based ephemeral validation among the best examples | No selection feedback at step 3 (finding 8) |
| Economy (`f.highlow`, `f.blackjack`, ...) | 1 step + `wait_for` message answer | Blackjack auto-stands on timeout; **in highlow the bet was lost (fixed)** | `marry` offer preserves the ring on timeout (good pattern) |
| Fun reaction commands (`f.slap/hug/...`) | If no argument, select panel (2 steps) | No defer in selection callback (fixed); dead select remained on timeout (fixed) | `trivia` timeout behavior is a model example |
| Leveling leaderboard | Paginated view, 180 sec | Buttons stayed dead on timeout (fixed) | `find_me` ephemeral error is good |
| Private voice panels | Persistent button/select/modal (2 steps) | A few callbacks had no defer (fixed); limit modal gave a wrong reason on 429 (fixed) | Lock/hide patterns are model examples |
| Suggestion/giveaway/forum/automod prefix commands | 1 step | Usage embeds consistent; language inconsistency exists (finding 11) | Forum deletion without confirmation |
| Events log embeds | Automatic | EmbedBuilder is effectively unused, 23 direct `discord.Embed` (finding 12) | Silently swallowed errors are widespread (finding 13) |

General scan: `wait_for` appears only in economy/fun games (timeout behavior correct in blackjack/trivia/marry, wrong in highlow); panel flows rely on `discord.ui.View` timeouts. `asyncio.sleep` uses: ticket close countdown (5 sec, intentional), between setup channel creations (0.5 sec, rate-limit — legitimate), game animations (intentional). No unnecessary user waiting was found.

## Findings (in priority order)

Each finding has an **impact** note. Those marked "Applied" were committed on this branch; the others were deliberately left for later work (with justification).

### 1. No defer in the ticket modal — the 3-second window can be exceeded
- **impact: high** — `Commands/tickets.py` `TicketReasonModal.on_submit`: the first response was given only after DB query + counter update + `create_text_channel`; on a slow API there is a risk of "interaction failed" and counter skipping.
- **Status: Applied.** `defer(ephemeral=True)` on the first line, responses moved to `followup.send` (commit `751444e`). Impact analysis: the modal is opened only via `send_modal` at `tickets.py:476`; there is no string dispatch.

### 2. In High-Low, the bet is lost on timeout
- **impact: high** — `Commands/economy.py` `highlow`: the bet is deducted up front; if no answer came within 20 sec the user lost their money. Blackjack in the same file ends the game on timeout, the marry offer preserves the ring on timeout — highlow was inconsistent.
- **Status: Applied.** On the timeout branch the bet is refunded via `add_wallet`, and the embed says "bet was refunded" (commit `f9f0d54`). Impact analysis: `add_wallet` is an existing shared helper (also used in the win branch); command registration/dispatch unchanged.

### 3. Interaction callbacks without/late defer (private_voice, fun)
- **impact: high** — `Commands/private_voice.py`: `force_delete` did not respond before deleting the channel, `bitrate_room` did not respond before editing the channel; `LimitModal.on_submit` was also unresponsive before the channel edit. `Commands/fun.py` `FunMemberSelectView.select_user`: the GIF request (5 sec timeout) could exceed the 3-second interaction window.
- **Status: Applied.** All three callbacks now do `defer(...)` on the first line + `followup.send`/`edit_original_response`; in the select, ownership/member checks are given via followup after the defer (commits `59b0c69`, `3149a9e`). Caller analysis: `FunMemberSelectView` is constructed only from two points in the same file (`slap`, `_send_reaction`); byte-for-byte behavior (message deletion + `ctx.send`-based callback) was preserved.

### 4. `timeout=None` panels do not survive restart; views with timeouts have no `on_timeout`
- **impact: high** — The ticket panel/close-claim, form review and setup panels are defined as persistent (`timeout=None`) but are not re-registered with `bot.add_view` when the cog loads; after a restart, buttons on old messages die silently. On the other hand, none of the 60/120/180/300-sec views define `on_timeout`: selects/buttons remain visible and the clicking user encounters an error.
- **Status: Partially applied.** `on_timeout` added for `FunMemberSelectView` (60 sec) and `LeaderboardView` (180 sec): controls are disabled and the message is updated (commits `3149a9e`, `98bd878`). **Remaining work:** `add_view` registration in `cog_load` for persistent panels and `on_timeout` for the other wizard views — not done in this slice because each panel's setup point had to be verified one by one.

### 5. Silent death on wizard/panel timeouts
- **impact: medium** — Mod panel member selection (120 sec), form summon (120 sec), form wizard steps (300 sec): when time expires the selection screen remains and the user does not know they must start over.
- **Status: Remaining work** (together with finding 4). Suggested pattern: in `on_timeout`, edit the message to say "süre doldu, `f.setup` ile yeniden başlatın".

### 6. In the mod panel, defer comes after `get_context`
- **impact: medium** — `Commands/administration/moderation.py`: the Nuke/Lock buttons and the member-selection timeout-removal branch call `bot.get_context(...)`, an API call, before deferring.
- **Status: Remaining work.** A small and safe transformation; not taken into the fix slice because the whole panel flow (together with examples whose modal patterns are in the correct order) must be reviewed separately.

### 7. No permission check in ticket close confirmation; confirmation is public
- **impact: medium** — `close_ticket`: anyone who can see the channel can open the confirmation prompt (the check present in claiming is absent here), the confirmation message is not ephemeral. It cannot be cancelled during the 5-sec countdown; a deletion error is silent via `except: pass`.
- **Status: Remaining work.** Suggestion: ephemeral confirmation + the same permission check as in claiming + a visible message in the channel on error.

### 8. No selection feedback at form wizard step 3
- **impact: medium** — Channel selections are saved and silently `defer()`ed; the user does not see which channel was selected, a missing selection is only noticed at "Devam" (error texts are good but late).
- **Status: Remaining work.** Suggestion: add a `**Log Kanalı:** <#...>` line to the embed in the callback and call `edit_original_response`.

### 9. Destructive operations without confirmation
- **impact: medium** — Mod panel Nuke, `f.forum_sil`, setup reset buttons run with a single click/command; although the confirmation view pattern exists in ticket closing, it is absent here.
- **Status: Remaining work.** Since it requires a behavior change (user habit), the confirmation pattern must be designed separately.

### 10. Inconsistent error path in prefix toggle commands + silent sync
- **impact: medium** — When `settings.py`/`db_settings.py` subcommands are called without arguments, instead of the in-file usage message they fall through to the global handler; the write syncing the two trees is swallowed via `except: pass` (the DB may fail silently while the user sees "opened").
- **Status: Remaining work.**

### 11. Language inconsistency (TR/EN mix)
- **impact: medium** — Suggestion and giveaway error/success texts are in English (`suggestions.py`, `giveaways.py`; also the `giveaway list` docstring gives wrong usage: `{prefix}list`), AutoMod user warnings are in English, forum docstrings are in English. Bonus: the suggestion text hardcodes `f.`, does not use `ctx.prefix`.
- **Status: Remaining work** (bulk text translation is separate work). In this slice only the nsfw usages carrying a docstring error were fixed (finding 14).

### 12. EmbedBuilder is effectively unused; visual language is inconsistent
- **impact: medium** — The `core/embed.py` docstring says "all cogs import this" but there are 0 uses in `Events/*`, 23 direct `discord.Embed`; the `main.py` help embeds are also Builder-less. Since the Builder adds no timestamp/footer, appearance differs between messages.
- **Status: Remaining work.** Suggestion: ready factory methods `success/error/log` on the Builder + gradual migration. Changing all embeds at once carries regression risk, so it was not touched in this slice.

### 13. Error messages are semi-central; some errors never reach the user
- **impact: medium** — The `main.py` prefix/slash error handlers produce different formats (plain text / embed) in the same codebase; `checks.py` specific messages are converted to generic text in prefix; there is an unreachable dead branch; for unknown errors in `CheckFailure` no message goes to the user, only a log is written. Also, the `leveling`, `owner`, `private_voice`, `role_sync` cogs have no `cog_command_error` — argument/permission errors fall to the global handler's raw text. Raw error leak examples: `economy.py`, `fun.py`, `utils.py`, `nsfw.py` ("An error occurred: {error}"), `private_voice` limit modal.
- **Status: Remaining work** (the raw error in the limit modal was cleaned in this slice, finding 3). Central formatter + dead-branch cleanup is separate, careful work.

### 14. Wrong usage docstrings (cannot find the command from help)
- **impact: low** — `Commands/nsfw.py`: the docstrings of the `hentai`/`feet`/`rule34` subcommands wrote `{prefix}hentai`; the real usage is `{prefix}nsfw hentai`. Similar errors also exist in leveling (`level_reward_add`), owner and utils docstrings.
- **Status: nsfw fixed** (commit `a136442`). leveling/owner/utils docstrings remain.

### 15. The 429 message in the limit modal gave a wrong reason
- **impact: low** — `LimitModal` on 429 said "isimler en fazla 10 dakikada 2 kez değiştirilebilir" (this is the rename limit; unrelated to editing the person limit) and in other errors showed `type(e).__name__ - {e}` to the user.
- **Status: Applied.** On 429, "biraz bekleyip tekrar deneyin", otherwise a generic message + `log.warning` (commit `59b0c69`).

### 16. Small consistency notes
- **impact: low** — `permissions.py` success messages are public, errors ephemeral (the reverse would be consistent); no range validation in the purge modal (the result still goes via followup); no `delete_after` in the AutoMod spam warning; the `yetki` group looks commands up by top-level name, so giving a subcommand name says "bulunamadı" and there is no autocomplete; `utils.about` has no interim message at the 0.5-sec measurement (prefix command, not a problem); `role_sync` has no progress update during a long scan (start/end messages exist, model pattern).
- **Status: Remaining work** (recording in the report is sufficient).

## Applied fixes (this branch)

| Commit | Change | Impact |
|---|---|---|
| `751444e` | `TicketReasonModal.on_submit` first-line defer + followup responses | high |
| `f9f0d54` | `f.highlow` bet refund on timeout | high |
| `59b0c69` | `private_voice`: `force_delete`/`bitrate_room`/`LimitModal` defer + limit error text cleanup | high/low |
| `3149a9e` | `fun`: member-select defer + select disable on 60-sec timeout | high/medium |
| `98bd878` | `leveling`: button disable on leaderboard 180-sec timeout | medium |
| `a136442` | `nsfw` docstring usages fixed as `nsfw <alt>` | low |
| `b16d0ff` | `tests/test_discord_ux.py` regression tests | — |

For each fix: before/after impact analysis (command registration, callers, string-dispatch grep), import smoke check of the relevant module, and no continuation without breakage evidence. Known environment note: if `Commands/tickets.py` is imported alone it raises a `discord.ext.tasks` attribute error (pre-existing; fine after `import discord.ext.tasks` — outside this task's scope, the test does this explicitly).

## Verification

- `python -m pytest tests/test_discord_ux.py -q` → **6 passed** (AST defer order, highlow refund branch, `on_timeout` presence, nsfw usage texts, import smoke).
- Each modified module (`tickets`, `economy`, `private_voice`, `fun`, `leveling`, `nsfw`) was additionally smoke-tested with `python -c "import ..."`.
- The existing `tests/test_api_endpoints.py` / `test_backend_oracle.py` do not touch these changes (web/api surface); not run.

## Walkthrough

1. **Opening a ticket:** Press the button on the panel → reason modal → send. Now the "düşünüyor" state is visible as soon as the modal is submitted; the window does not fill up while the channel is being created. When the channel opens, an ephemeral confirmation message + a ticket embed in the channel arrive. If 3 active tickets have been reached, the same ephemeral error message appears (now via followup).
2. **High-Low:** If `higher`/`lower` is not typed within 20 sec of `f.highlow 100`, the embed turns orange: "Timed out! Your 100 coins bet was refunded." and 100 is written back to the balance. If answered, the previous flow is unchanged (correct guess 2×, loss on wrong).
3. **Private voice room:** "Odayı Zorla Sil" on the panel → first a brief "düşünüyor" state, then the ephemeral result. "Ses Kalitesi" → the button label is updated with the new kbps (the previous panel message is edited). In the "Kişi Limiti" modal an invalid number is still reported immediately; a valid number is confirmed via followup after defer; the API limit (429) is no longer confused with a name change, and raw error text does not go to the user (it is written to the log).
4. **Reaction selection:** `f.slap` without arguments → member selection. When a selection is made, after defer the selection menu is deleted and the result with the GIF is posted to the channel. If no selection is made within 60 sec, the menu goes passive (no clicking/no dead select remains).
5. **Leaderboard:** `f.leaderboard_xp` pages usable for 180 sec; when time expires the prev/next/find buttons look passive, and accidental-click errors do not occur.

## Remaining work suggestion (in order)

1. `cog_load` + `add_view` registration for persistent panels and `on_timeout` for the remaining wizard views (findings 4–5).
2. Mod panel `get_context`/defer order + Nuke/Lock/forum_sil confirmation patterns (findings 6, 9).
3. Ticket close confirmation ephemeral + permission check (finding 7).
4. Central error formatter: clean up raw `{error}` leaks, handlers for the `leveling`/`owner` cogs, dead-branch cleanup (finding 13).
5. EmbedBuilder factory methods and Events migration (finding 12); language unification translation (finding 11).
