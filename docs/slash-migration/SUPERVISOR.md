# Slash Migration — Supervisor Status File

This file is updated regularly by the **independent supervisor**. Purpose: show the slash
migration's progress, open gaps and broken points at a glance.
The automatic block below is rewritten by `docs/slash-migration/supervisor_check.py`
between the `<!-- SUPERVISOR:OTOMATIK:* -->` markers; manual notes can be added outside
this block.

## How it works

| Component | Path | Task |
|---|---|---|
| Checker | `docs/slash-migration/supervisor_check.py` | Read-only AST scan: slash/prefix inventory, permission/defer/guild_only/describe/sync signals, report progress |
| Status file | `docs/slash-migration/SUPERVISOR.md` | This file; the automatic block is refreshed on every run |
| Cron job | `kumiho-slash-supervisor` · `9ec01d014edd` (every 30 min) | `%LOCALAPPDATA%\hermes\scripts\kumiho_slash_supervisor.py` wrapper → runs the checker; delivery: `local` (output in run history) |
| Machine state | `~/.hermes/state/kumiho-slash-supervisor/state.json` | Previous run summary (change/delta computation) |

Manual run:

```bash
# yalnız özet
python docs/slash-migration/supervisor_check.py --repo .
# durum dosyasını da güncelle
python docs/slash-migration/supervisor_check.py --repo . --update
# makine-okunur çıktı
python docs/slash-migration/supervisor_check.py --repo . --json
```

Cron status:

```bash
hermes cron list | grep -A4 kumiho-slash-supervisor
hermes cron runs 9ec01d014edd              # son çalışmalar
hermes cron run 9ec01d014edd               # hemen çalıştır
```

The checker **never modifies production code** and never touches the network; it only writes the
automatic block in this file and its own state under `~/.hermes/state`. If the file is not
tracked in git (the branch has not been merged yet), the output
goes to `~/.hermes/state/kumiho-slash-supervisor/SUPERVISOR.md`.

## Manual notes

- 2026-12-11: The first independent audit is complete; detailed findings and recommendations
  are in [`audit-raporu.md`](audit-raporu.md) (P0/P1/P2, in priority order).
- The supervisor reads the `- [ ]` / `- [x]` boxes in `audit-raporu.md` as a progress
  indicator. When an item is closed, change its box to `[x]`; the next
  run will reflect the progress automatically.
- Within this task's scope **no code was changed**; only the audit, report and monitoring
  setup were created.
- After the branch is merged into the main branch, the supervisor updates this file in the working tree
  (it does not commit). If you do not want `git status` to look permanently dirty,
  run the cron without `--update` or add the file to `.git/info/exclude`;
  in that case the output stays under `~/.hermes/state/.../SUPERVISOR.md`.

<!-- SUPERVISOR:OTOMATIK:BASLANGIC -->
### Automatic status — 2026-12-12 18:05 Turkey Standard Time

- **Branch / HEAD at audit time:** `night/wallet-history-purge` @ `ec321a4` · dirty files: 16
- **Inventory:** slash 43 commands + 14 subcommands + 4 groups · prefix 120 commands + 58 subcommands (18 groups)
- **Audit progress:** 0/15 items closed
- **Open items:** P0-1, P0-2, P1-1, P1-2, P1-3, P1-4, P1-5, P2-1, P2-2, P2-3, P2-4, P2-5, P2-6, P2-7, P2-8
- **Open findings:** 9 (P0:0 P1:3 P2:6)

| ID | Priority | Status | Finding | Measurement |
|---|---|---|---|---|
| KIRIK | P0 | ✅ closed | Syntax error (command file cannot be parsed) | none |
| P0-1 | P0 | ✅ closed | Prefix check (kumiho_check) in slash commands — permission check dead | none |
| P0-2 | P0 | ✅ closed | No tree.sync() at startup (slash commands may go stale) | tree.sync() found in main.py |
| P1-1 | P1 | ✅ closed | No defer / network call before response (3 s risk) | no defer: 0/57; risky path: /say |
| P1-2 | P1 | ❌ open | No guild_only (wrong behavior in DM) | /yetki ekle, /yetki kaldir, /yetki listele, /komut-kapat, /komut-ac, /panel-yetki ekle (+39) |
| P1-3 | P1 | ❌ open | Parameter description (app_commands.describe) missing | /yetki listele, /panel-yetki listele, /joke, /rage listele, /meme, /cat (+11) |
| P1-4 | P1 | ❌ open | Permission key is the leaf name (qualified_name not used) | core/checks.py uses interaction.command.name; /yetki ekle and /panel-yetki ekle collide |
| P1-5 | P1 | ✅ closed | No response to the user on generic app command errors | generic branch responds |
| P2-1 | P2 | ❌ open | Response format inconsistent (embed / plain text) | embed: 6 · plain text: 51 |
| P2-2 | P2 | ✅ closed | Admin mutations are public (not ephemeral) | none |
| P2-3 | P2 | ❌ open | Naming/docstring rule (hyphen-underscore, {prefix} usage) | hyphen: /komut-kapat, /komut-ac; {prefix} in doc: none |
| P2-4 | P2 | ❌ open | No default_permissions at group level | 4/4 groups without permission |
| P2-5 | P2 | ❌ open | Prefix/slash dual-maintenance risk (inventory difference) | prefix 120+58 · slash 43+14 |
| P2-6 | P2 | ✅ closed | No slash regression test | test files mentioning app_commands: 4 |
| P2-7 | P2 | ❌ open | No cooldown on slash commands | /yetki ekle, /yetki kaldir, /yetki listele, /komut-kapat, /komut-ac, /panel-yetki ekle (+51) |
| P2-8 | P2 | ❌ open | No localization (locale) | no name_localizations/description_localizations (TR-only) |

- **Change (vs. previous run):** no changes

_Last run: 2026-12-12 18:05 Turkey Standard Time · supervisor v1.0 · read-only_
<!-- SUPERVISOR:OTOMATIK:BITIS -->
