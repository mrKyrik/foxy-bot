# EMU-EVAL-R4 — Classification of the two remaining R4 findings (Undo / history) + `wallet leaderboard`

- Scope: classify EMU-R4-P3's two open findings and EMU-R4-P5's incidental finding as
  **A** (product) or **B** (emulator), with source + runtime-probe evidence.
  No product, test, or emulator code was changed; probes ran from scratch.
- Method: read the product paths (`Commands/administration/moderation.py`,
  `Commands/economy.py`, `core/database.py`) and the emulator (`docs/night-shift/ux-sim/fixtures.py`,
  `emu/engine.py`), then drove the real emulator engine in-process
  (persona `p3`/`tr` for moderation, `p5`/`tr` for economy) with logging captured.
  Probe script + full output were kept in scratch during the run; the decisive excerpts are quoted below.
- Inputs: `emu-runs/persona-p3-report-r4.md` (+ transcript), `emu-runs/persona-p5-report-r4.md` (+ transcript).

## Verdict summary

| # | Finding (R4 surface) | Class | Sev | Same root? | Ship-blocking? |
|---|---|---|---|---|---|
| F1 | Geri Al (`modundo:btn_undo`) always returns the product's own `❌ Geri alma uygulanamadı` embed; warn count never drops (P3 A21–A23, A27) | **B** | 2 | F2a (same `warns` schema gap) | No — emulator only |
| F2a | `f.kayit uyarilar alex` → generic `Bir şeyler ters gitti`; no-arg member-select path → act `TypeError 'NoneType' object is not subscriptable` (P3 A15, A17) | **B** | 2 | F1 | No — emulator only |
| F2b | Panel Geçmiş and `f.modlogs` show `Hiçbir kayıt bulunamadı` / `Son 7 günde kayıt bulunamadı` although warns were recorded with a rising counter (P3 A20, A24–A25) | **B** | 2 | No — separate missing-method gap, same family | No — emulator only |
| F3 | `wallet leaderboard` documented by help but generic-crashes in prefix (`f.`) and slash (`/`) spellings (P5 acts 10, 16) | **B** | 3 | No | No — emulator only |

**All three questions resolve to class B.** No product defect was found on these paths;
no FIXLIST-R4 *product* card is raised. Four small harness cards are proposed below because
these gaps block emulator-level proof of Y2 (warn + undo + history), Y5 (period filtering over
real rows), and member discovery — they must close before the next emu round can claim those
scenarios proven, but none of them gates a product ship.

Caveat on F1/F2a: the real `warns` DDL is not in this repo (no `.sql` defines it; the Oracle
schema is external). The B classification rests on the product-wide presupposition — the warn
INSERT omits `warn_id`/`timestamp` and relies on DB generation (`moderation.py:1065-1071`),
`clearwarn` addresses rows by `warn_id` (`:1242,1285`), and the UI prints `#<warn_id>`
(`:1158`). If a live-schema check ever showed no identity/default behind those columns, F1/F2a
would flip to A. That check is written into card FIXLIST-R4-B1 as its verification step.

## F1 — Geri Al execution fails (B, sev-2)

### Product path (write/read symmetric, same `warns` table)

- `warn()` inserts the row: `INSERT INTO warns (guild_id, user_id, mod_id, reason)` (`moderation.py:1065-1071`),
  then reads the count back from the same table (`:1075-1079`) and captures the largest `warn_id` for undo (`:1084-1091`).
- The undo closure `_undo_warn` re-resolves the id if none was captured
  (`SELECT warn_id FROM warns WHERE guild_id=? AND user_id=? AND mod_id=?`, `:1097-1107`),
  raises `ValueError("warn undo: warn_id bulunamadi")` only if still none (`:1108-1109`),
  and deletes by id (`DELETE FROM warns WHERE warn_id=?`, `:1110-1112`).
- `ModUndoView.btn_undo` (`:2377-2398`) claims the view, awaits `on_undo`, and on exception
  logs it and sends the generic `mod.undo_failed` embed (`:2393-2397`) — the product's own
  error embed P3 saw is exactly this deliberate fail-soft, not an act error.

### Emulator deviation (FakeDB lazy schema)

- FakeDB creates tables lazily from the INSERT column list (`fixtures.py:193-196, 288-297`).
  First touch of `warns` therefore yields only `(guild_id, user_id, mod_id, reason)`;
  `warn_id` is added later by the `no such column` retry (`fixtures.py:301-307`) as a plain
  nullable column via `_fake_col_def` (`:145-155`) — no PRIMARY KEY, no autoincrement, no default.
- There is **no `warns` entry** in `_FAKE_COLUMN_DEFAULTS` (`fixtures.py:103-142` registers
  economy/economy_extras/ticket_settings/inventory/command_permissions/levels only).
- Consequence: every inserted warn row carries `warn_id = NULL` forever. Both the capture at
  warn time and the undo-time re-resolution find only NULLs, so `_undo_warn` raises at
  `moderation.py:1109` on every click, deterministically, on both the panel-warn and
  direct-warn routes.

### Probe evidence (in-process emulator, persona p3)

After `f.warn alex tekrar eden spam` (which rendered `⚠️ Uyarı Verildi`, Toplam Uyarı: 1)
the FakeDB `warns` table was:

```
warns cols: ['guild_id:', 'user_id:', 'mod_id:', 'reason:', 'warn_id:']
  row: ('3001', '1003', '1002', 'tekrar eden spam', None)
```

Clicking `modundo:btn_undo` then produced, in the captured product log:

```
ERROR Commands.administration.moderation ModPanel undo failed: <@1003> uyarısı geri alındı
  File "...\moderation.py", line 2392, in btn_undo
    result = await self.on_undo(interaction)
  File "...\moderation.py", line 1109, in _undo_warn
    raise ValueError("warn undo: warn_id bulunamadi")
ValueError: warn undo: warn_id bulunamadi
```

and the `warns` row was still present afterwards (count never drops — matches P3 A27).
`db.errors` stayed empty: the failure is silent at the SQL layer, exactly because NULL is a
legal value in the lazily-created column.

### Minimal fix (harness)

Card **FIXLIST-R4-B1 — FakeDB `warns` schema: generated `warn_id` + `timestamp` defaults**:
when FakeDB creates the `warns` table (including the `_create_table`/`_add_column` paths),
`warn_id` must be `INTEGER PRIMARY KEY AUTOINCREMENT` and `timestamp` must default to
`CURRENT_TIMESTAMP`, mirroring the schema the product code presupposes. An `ALTER`-added
column cannot become a PK after the fact, so the special-case belongs in `_create_table`
first-touch (and the later `no such column` retry must not be the path that introduces them).
Verification: P3 pin — warn → row has non-NULL `warn_id` → Geri Al click deletes it, count drops.

## F2a — `f.kayit uyarilar` generic crash / select act error (B, sev-2, same root as F1)

### Product path

`warns()` (`moderation.py:1199-1222`) renders `_warns_embed` (`:1134-1167`), which selects
`warn_id, reason, mod_id, timestamp FROM warns` (`:1138-1144`) and formats
`row['timestamp'][:10]` (`:1159`). Read table = write table (F1). On the real schema
`timestamp` is DB-generated, so the subscript is safe there.

### Emulator deviation

Same lazy-schema gap as F1: `timestamp` is added as a plain nullable column after the row
already exists, and the warn INSERT never sets it — every row has `timestamp = NULL`.

### Probe evidence

After the F2a probe sequence the table read:

```
warns cols: ['guild_id:', 'user_id:', 'mod_id:', 'reason:', 'warn_id:', 'timestamp:']
  row: ('3001', '1003', '1002', 'tekrar eden spam', None, None)
```

and `f.kayit uyarilar alex` logged:

```
ERROR main Komut hatası [kayit uyarilar]: Command raised an exception: TypeError: 'NoneType' object is not subscriptable
  File "...\moderation.py", line 1222, in warns
  File "...\moderation.py", line 1159, in _warns_embed
    f"... • {row['timestamp'][:10]}\n\n"
TypeError: 'NoneType' object is not subscriptable
```

This is one root with two surfaces: the typed-argument form surfaces the central generic
embed (P3 A15); the member-select form reaches the same render inside the select callback,
where the emulator reports it as an act error instead of a bot message (P3 A17,
`TypeError("'NoneType' object is not subscriptable")`).

Optional product hardening (not a defect, sev-3, not required for ship): `_warns_embed`
could subscript defensively (`(row['timestamp'] or '')[:10]`) the way other paths guard
legacy rows. On the real schema this changes nothing; raised only as a nice-to-have.

### Minimal fix (harness)

Same card as F1 (**FIXLIST-R4-B1**): the `timestamp DEFAULT CURRENT_TIMESTAMP` half of the
`warns` schema fix closes F2a as well. Verification: `f.kayit uyarilar alex` renders the
warning list with a date; the no-arg select path renders the same list instead of an act error.

## F2b — Panel Geçmiş / `f.modlogs` always empty (B, sev-2, *different* root, same family)

### Product path (write/read symmetric, `admin_events` table)

- Every moderation action is logged via `_log` → `db.log_admin_event(...)`
  (`moderation.py:223-240`), and `warn()` calls it right after the INSERT (`:1072`).
  Real implementation: `INSERT INTO admin_events (guild_id, admin_id, action_type, target_id, reason, timestamp) VALUES (..., SYSTIMESTAMP)`
  (`core/database.py:687-693`).
- Both history surfaces read that same table: `_modlogs_embed` calls
  `db.fetch_admin_events(since=..., guild_id=..., target_id=..., limit=...)` (`moderation.py:1901-1906`),
  shared by `f.modlogs`/`/kayit liste` (`:1971-1980`) and the panel Geçmiş button.
  Real implementation: `SELECT * FROM admin_events WHERE guild_id=? [AND target_id=?] [AND timestamp>=?] ORDER BY timestamp DESC ...`
  (`core/database.py:913-920`).
- So the design is *not* "warns rows should appear in modlogs by construction" — they appear
  because `_log` writes a parallel `admin_events` row for every warn. The product write and
  read sides agree.

### Emulator deviation

FakeDB implements neither method. Both fall through `__getattr__` to the silent `_noop`
coroutine (`fixtures.py:37-38, 397-399`): `log_admin_event` writes nothing and
`fetch_admin_events` returns `None`. `_modlogs_embed` therefore always filters `None` down
to `[]` (`filter_modlog_rows`, `moderation.py:2106-2119`) and renders the empty body —
period text included, which is why P3's Y5 period probes "worked" while never showing a row.

### Probe evidence

Direct calls against the harness DB (after a real in-session warn):

```
hasattr log_admin_event: True -> <function _noop at 0x...>
fetch_admin_events(guild=3001, target=1003) -> None
log_admin_event(...) -> None
tables after direct log_admin_event: [..., 'warns']        # no 'admin_events' table, ever
```

### Minimal fix (harness)

Card **FIXLIST-R4-B2 — FakeDB `log_admin_event`/`fetch_admin_events`**: implement both on
FakeDB's sqlite connection, mirroring `core/database.py:674-693` and `:896-920`
(`SYSTIMESTAMP` is already translated by `_fake_translate`, `fixtures.py:75-85`; honor the
`since` kwarg so `_modlogs_embed`'s period filter is genuinely exercised, not just its
Python-side fallback). Verification: warn → panel Geçmiş shows the WARN row → modlogs
period filter (7g vs hepsi) separates an artificially aged row.

## F3 — `wallet leaderboard` crashes in both spellings (B, sev-3)

### Product path (registered and dispatched correctly)

Help documents `f.wallet [leaderboard|lb|richest]`; the subcommand is registered on the
wallet hybrid group (`economy.py:2781-2788`) and its body queries
`SELECT user_id, wallet, bank FROM economy WHERE guild_id=? ORDER BY (wallet+bank) DESC LIMIT 10`
(`:2792-2795`), then renders with `thumbnail=ctx.guild.icon.url if ctx.guild.icon else None`
(`:2820`). In discord.py a `Guild.icon` always exists (`Asset | None`), so this line is safe
in product for both the prefix and the slash (hybrid app-command) forms.

### Emulator deviation

`FakeGuild` defines no `icon` attribute (`fixtures.py:550-567`: id/name/owner_id/roles/
channels/members/`me`/`default_role`/`_state` only). The first evaluation of
`ctx.guild.icon` raises `AttributeError` — the subcommand *was* dispatched correctly
(the error is raised inside the leaderboard body, named `[wallet leaderboard]`), it dies at
render time. Honest scoping note: in the emulator the slash act rides the same prefix
dispatch (`emu/engine.py:1054-1076`, hybrid commands share checks/converters), so the emu
slash crash proves the shared body, not a separate app-command registration; the product
registration itself (`economy.py:2781-2788`, `@wallet_group.command`) is present and sound.

### Probe evidence

Both `f.wallet leaderboard` (prefix) and `/wallet leaderboard` (slash act) after `f.daily`
funded the guild logged:

```
ERROR main Komut hatası [wallet leaderboard]: Command raised an exception: AttributeError: 'FakeGuild' object has no attribute 'icon'
  File "...\economy.py", line 2820, in leaderboard
    thumbnail=ctx.guild.icon.url if ctx.guild.icon else None,
AttributeError: 'FakeGuild' object has no attribute 'icon'
```

### Minimal fix (harness)

Card **FIXLIST-R4-B3 — `FakeGuild.icon` surface**: add `self.icon = None` in
`FakeGuild.__init__` (a `SimpleNamespace(url=...)` if a non-empty thumbnail is ever wanted).
Verification: `f.wallet leaderboard` and `/wallet leaderboard` render the ranked embed;
the empty-economy neutral embed still renders on a fresh session.

## Cross-checks against the R4 transcripts

- P3 A13/A14 (`⚠️ Uyarı Verildi`, counter 1→2) worked because the warn INSERT + count
  SELECT only need the four lazily-created columns — consistent with F1/F2a being purely
  `warn_id`/`timestamp` gaps.
- P3 A27 (counter reaches 3 after three Geri Al clicks) is the expected consequence of
  F1: `DELETE ... WHERE warn_id=?` is never reached.
- P3 A24–A26 (period text correct, lists always empty) matches F2b: `_modlogs_embed`'s
  period rendering runs before/independently of the `None` rows it filters.
- P5 acts 10/16 (generic crash, both spellings) match F3's single render-time line; P5's
  other wallet/pay forms worked because they never touch `guild.icon`.

## FIXLIST-R4 (all harness-side; no product cards)

| Card | Touch point | Closes | Sev |
|---|---|---|---|
| FIXLIST-R4-B1 — FakeDB `warns` schema (`warn_id` PK autoincrement + `timestamp` default at first-touch creation) + live-schema presupposition check | `docs/night-shift/ux-sim/fixtures.py` (`_create_table`/`_FAKE_COLUMN_DEFAULTS` area) | F1, F2a | 2 |
| FIXLIST-R4-B2 — FakeDB `log_admin_event` + `fetch_admin_events` (sqlite-backed, `since`-aware) | `docs/night-shift/ux-sim/fixtures.py` (new methods, ahead of `__getattr__`) | F2b | 2 |
| FIXLIST-R4-B3 — `FakeGuild.icon` attribute | `docs/night-shift/ux-sim/fixtures.py` (`FakeGuild.__init__`) | F3 | 3 |

Pin tests to add with each card (in `tests/test_ux_emulator.py` style): undo deletes the row
and the counter drops; `kayit uyarilar` renders with a date on both typed and select paths;
a logged warn appears in panel Geçmiş and `f.modlogs` (and ages out under `7g`);
`wallet leaderboard` renders ranked rows in both spellings.

## Ship decision

**Nothing here must close before ship.** All three findings are emulator-surface gaps
(class B); the product paths are internally consistent (`warns` write/read, `admin_events`
write/read, hybrid-group leaderboard registration) and no product change is proposed.
The harness cards above must close before the *next emulator round* claims Y2 undo/history
execution, Y5 period filtering over real rows, or leaderboard-based member discovery as
proven — currently those surfaces cannot be evidenced in the emulator at all, which is a
test-rig limitation, not a product defect.
