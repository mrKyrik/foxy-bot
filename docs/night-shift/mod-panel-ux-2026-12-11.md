# Moderation Panel UX — Button + Modal + Confirmation Flow Research and Development Report

**Date:** 2026-12-11 10:26 (Asia/Istanbul)
**Scope:** `Commands/administration/moderation.py` — `f.modpanel` single entry point
**Status:** Implemented and tested (no push/deploy)

---

## 1. Research — current state (before the change)

### 1.1 Registered commands and entry points

The `Moderation` cog in `Commands/administration/moderation.py` registers the following commands protected with `@kumiho_check("owner")`: `kick`, `ban`, `unban`, `softban`, `timeout`, `untimeout`, `purge`, `slowmode` (alias `yavasmod`, `slow`), `warn`, `warns`, `clearwarn`, 6 voice commands, `create_channel`, `delete_channel`, `nuke`, `modlogs` (alias `history`) and the panel entry `modpanel` (alias `mod_panel`, lines 782–791). There is no slash command; all entry points are `f.` prefixed text commands and permission is resolved through `kumiho_check("owner")` → `evaluate_kumiho_permissions` in `core/checks.py` with DB role / administrator / server owner logic.

### 1.2 Existing panel pattern (problems)

The panel already existed (`ModPanelView`, 8 buttons: Kick, Ban, Softban, Mute/Unmute, Purge, Nuke, Lock/Unlock, Slowmode) but the flow was not confirmation-based:

| # | Finding | Evidence (previous state) |
|---|-------|---------------------|
| 1 | **Destructive action without confirmation:** `ReasonModal.on_submit` (kick/ban/softban), `TimeoutModal.on_submit` and `PurgeModal.on_submit` applied the action directly as soon as the modal closed; there was no confirmation screen. | old lines 834–841, 875, 901 |
| 2 | **No Unban button:** The panel had no unban; `f.unban <id>` required typing the ID manually. | `ModPanelView` button list |
| 3 | **Nuke in one click:** `btn_nuke` cloned and deleted the channel without confirmation. | old lines 996–1001 |
| 4 | **No step-based permission on buttons:** The panel opened with a message everyone could see (not `ephemeral`) and the button callbacks checked neither the person who opened the panel nor the current permission. Because the cog methods were called directly, the `@kumiho_check` decorator did not run either. | `modpanel` → `ModPanelView(self)`, callback bodies |
| 5 | **`get_context` before `defer`:** Inside `btn_nuke` and `btn_lock`, `bot.get_context(...)` came before the `interaction.response.defer()` call (violation of the 3-second rule; the S6 fix was not yet at the base of this branch). | old lines 998, 1005 |
| 6 | **No range check in the Purge modal:** There was no count check; the 1–500 range was only checked on the command path. | old `PurgeModal.on_submit` |
| 7 | Removing a timeout (on a timed-out member) in Timeout was also applied directly without confirmation. | old lines 938–945 |

### 1.3 Impact analysis (registration / callers / string dispatch)

- `ModPanelView`, `MemberSelectView`, `ReasonModal`, `TimeoutModal`, `PurgeModal`, `SlowmodeModal`: used only inside `moderation.py`; there is no other caller anywhere in the repo (verified with `grep`). `FunMemberSelectView` in `fun.py` is an independent class and is unaffected.
- There is no string dispatch by command names; `web/api/commands_list.json` is only the user-visible command list — the `purge`, `ban` etc. records were kept exactly, `unban` was already in the list.
- The `bot.dispatch("mod_action", ...)` logging path (`_log`) did not change; since the same cog methods are called after confirmation, DM/DB logs are written in the same way.
- `owner_id` was added to the `__init__` signatures of the Modal/View classes (default `None` = backward compatible); the 5 `MemberSelectView(...)` calls on the text command paths were updated with `ctx.author.id`.
- Parallel sub-agent tasks for independent subtasks were tried; the `delegate_task` backend returned a schema error (`context-carry` rejection), so neither attempt could start. The impact analysis and test audit were done directly with `grep`/reading.

## 2. Development — new flow

Single entry point **`f.modpanel`** (alias `f.mod_panel`), ephemeral opening, `EmbedBuilder` body. Flow: **button → (member selection and/or modal) → confirmation view → action**.

### 2.1 Added / changed (`Commands/administration/moderation.py`)

- **`Moderation._can_use_panel(interaction)`** — re-evaluates `evaluate_kumiho_permissions(..., "modpanel", "owner")` at every step; returns fail-closed on error. Since the decorator does not run on direct calls, permission is mandatory here.
- **`Moderation._panel_ctx(interaction)`** — `get_context` was moved to only after `defer()`.
- **`ModConfirmView`** (new) — single confirmation view: ✅ Onayla / ❌ Vazgeç, `timeout=120`. It cannot be used by anyone other than its owner (`interaction_check` + check inside the callback), the confirmation can be used once, permission is re-checked at the moment of confirmation, then the cog method is called according to the action: `purge`, `kick`, `ban`, `softban`, `timeout`, `untimeout`, `unban`, `nuke`. The hierarchy check (`can_moderate`) still runs inside the cog methods at action time exactly as before.
- **`PurgeModal`** — `defer()` is the first line; the count is validated with `parse_purge_amount` (1–500); it no longer deletes directly and shows the confirmation view. Example flow: Purge button → modal *"Silinecek Mesaj Sayısı"* → confirmation *"#kanal kanalından N mesaj toplu silinecek"* → Onayla → `purge`.
- **`UnbanModal`** (new) — asks for user ID + optional reason; checks whether the ID is numeric, and after confirmation `unban` runs. An **Unban** button was added to the panel.
- **`ReasonModal` / `TimeoutModal`** — no longer apply kick/ban/softban/timeout directly; `defer()` is the first line, then permission check, then the confirmation view. In Timeout, the duration and the 28-day (40320 min) limit are validated at the modal stage.
- **`MemberSelect`** — owner + permission check; untimeout on a timed-out member now goes to the confirmation view.
- **`ModPanelView`** — carries `owner_id`, `interaction_check` only allows the person who opened the panel. Kick/Ban/Softban/Mute: `defer()` → permission → member selection. Purge/Unban/Slowmode: permission → modal. Nuke: `defer()` → permission → confirmation view (one-click nuke removed). Lock/Unlock and Slowmode remained without confirmation because they are reversible, but a permission check was added.
- **`parse_purge_amount`** — pure validation helper, unit testable.

### 2.2 `defer()` rule exception

In buttons that open a modal, `defer()` cannot be the first line: on Discord the modal must be the interaction's first response; `send_modal` after `defer` raises an error. Therefore, in modal-opening steps the order is **permission check → `send_modal`**. In modal `on_submit`s, member-selection buttons and confirmation buttons, the first line is `await interaction.response.defer(ephemeral=True)`.

## 3. Tests — red proof → green

First, tests expecting the new flow were written and run before the change: **13 tests, 13 errors** (new symbols missing: `ModConfirmView`, `UnbanModal`, `evaluate_kumiho_permissions` import, button callback signatures). After the implementation:

```
$ python -m unittest tests.test_modpanel_ux
Ran 13 tests in 0.4s — OK
$ python -m py_compile Commands/administration/moderation.py — OK
```

Scope of `tests/test_modpanel_ux.py` (no live Discord, `AsyncMock` interaction/cog):

1. The Purge modal does not delete directly with a valid count, shows the confirmation view, and the `amount` payload is correct.
2. The Purge modal rejects invalid counts (`abc`, `0`, `999`, `-5`) and shows no confirmation.
3. Without permission, the Purge modal does not show a confirmation view.
4. The confirmation button runs purge exactly once; Vazgeç never runs it.
5. A user who is not the panel owner cannot execute the confirmation.
6. Kick `ReasonModal` does not kick directly, it shows the confirmation view.
7. The Timeout modal does not show confirmation with an invalid duration; with a valid duration the `minutes` payload is correct.
8. Unban modal → confirmation → `unban` fully end-to-end.
9. The panel has Unban/Purge/Kick/Ban/Nuke buttons; without permission the Purge button does not open a modal; another user cannot pass `interaction_check`.

Note: The existing `tests/test_api_endpoints.py` and `tests/test_backend_oracle.py` require an Oracle DB connection, so they were not run in this environment; the changes only affect `moderation.py` and the new test, and these files were not touched.

## 4. Walkthrough (from the admin's perspective, bulk delete)

1. The admin types `f.modpanel` → the ephemeral panel opens (Kick, Ban, Softban, Mute/Unmute, Unban, Purge, Nuke, Lock/Unlock, Slowmode).
2. Clicks the **Purge** button → the bot checks permission and opens a modal: *"Silinecek Mesaj Sayısı"*.
3. The admin types `50` and submits → the bot re-checks permission and shows **confirmation**: *"Bu kanaldan 50 mesaj toplu silinecek. Onaylıyor musunuz?"* [✅ Onayla] [❌ Vazgeç].
4. Onayla → deletion is performed via the same path as `f.purge 50`, and the result and mod log are written as usual. Vazgeç → nothing is deleted.

For timeout/kick/ban, step 2 is member selection + reason/duration modal, for unban it is the ID modal; the confirmation step is common.

## 5. Out of scope

No push, deploy, SSH, `.env` or DB schema changes were made. Text commands (`f.kick @üye sebep` etc.) continue to work backward compatibly — the panel is the button path of the same actions.
