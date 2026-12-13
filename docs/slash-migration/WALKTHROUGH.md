# Walkthrough — Slash Audit + Supervisor Setup

Task: `t_be62b373` · Branch: `night/slash-audit` · Date: 2026-12-11
**No** code changes; only the audit, report and monitoring setup.

## 1. What was delivered

| File | Purpose |
|---|---|
| `docs/slash-migration/audit-raporu.md` | Independent audit; 15 items, prioritized P0/P1/P2, with line evidence |
| `docs/slash-migration/SUPERVISOR.md` | Status file; the `<!-- SUPERVISOR:OTOMATIK:* -->` block is refreshed on every run |
| `docs/slash-migration/supervisor_check.py` | Read-only checker (AST + static signals) |
| `%LOCALAPPDATA%\hermes\scripts\kumiho_slash_supervisor.py` | Cron wrapper (outside the repo, due to the cron `--script` requirement) |
| Cron job `kumiho-slash-supervisor` (`9ec01d014edd`) | Every 30 min, `--no-agent` (not dependent on an LLM) |

## 2. Audit summary

Inventory: **11 slash commands** (5 single + 6 subcommands, 2 groups) and a **150-command prefix surface**
(109 top-level + 41 subcommands, 13 groups).

- **P0-1:** The 8 slash commands in `permissions.py` use `@kumiho_check` (the prefix check);
  since `discord.py` app commands only read `__discord_app_commands_checks__`, the permission
  check never runs. `kumiho_app_check` was imported but never used.
- **P0-2:** There is no `tree.sync()` at `main.py` startup; slash commands are only
  synced by the owner's `f.sync` command, and only at guild scope.
- **P1:** No `defer` in 11/11 commands (especially `/form_mesaji_gonder` is risky), no `guild_only`,
  `app_commands.describe` 0, and because the permission key is `interaction.command.name` (leaf),
  `/yetki ekle` and `/panel-yetki ekle` collide; generic errors go unanswered.
- **P2:** embed/ephemeral inconsistency, naming/docstring rules, group permissions, dual maintenance,
  missing tests/cooldown/l10n.

Details and evidence lines: `docs/slash-migration/audit-raporu.md`.

## 3. Verifying the supervisor (manual)

```bash
# 1) Özet çıktı (kod değiştirmez, dosya yazmaz)
python docs/slash-migration/supervisor_check.py --repo .

# Beklenen (bu commit itibarıyla):
# [slash-supervisor] ... · slash 5 komut + 6 alt + 2 grup · prefix 109+41
# [slash-supervisor] denetim: 0/15 kapalı · açık bulgu 15 · P0: P0-1, P0-2 · P1: ...

# 2) Durum dosyasını güncelle
python docs/slash-migration/supervisor_check.py --repo . --update
sed -n '/SUPERVISOR:OTOMATIK:BASLANGIC/,/SUPERVISOR:OTOMATIK:BITIS/p' docs/slash-migration/SUPERVISOR.md

# 3) Makine-okunur çıktı
python docs/slash-migration/supervisor_check.py --repo . --json | head -40
```

The checker only writes: the `SUPERVISOR.md` automatic block (if the file is tracked in git)
and `~/.hermes/state/kumiho-slash-supervisor/state.json` (delta computation). No network access.

## 4. Cron job verification

```bash
hermes cron list | grep -A6 kumiho-slash-supervisor
hermes cron status
hermes cron runs 9ec01d014edd                 # son çalışmalar
hermes cron run 9ec01d014edd                  # hemen bir kez çalıştır
```

The job runs in `--no-agent` mode: no LLM call, unaffected by provider/rate-limit issues.
The wrapper first looks for the checker in the working tree; if absent, it takes it from the
`night/slash-audit` ref via `git show` into a temporary file — i.e. it works even before the branch is merged.
It never writes outside the repo (before merger, the status file
goes under `~/.hermes/state/.../SUPERVISOR.md`).

## 5. How progress is tracked

Every item in `audit-raporu.md` is a checkbox:

```markdown
- [ ] P0-1 Slash komutlarda `@kumiho_check` ...   → açık
- [x] P0-1 ...                                    → kapalı
```

The supervisor counts the boxes every 30 minutes; in the `SUPERVISOR.md` block
`Denetim ilerlemesi: X/15 madde kapalı` and the open ID list appear. When a fix
is made, the box must be set to `[x]` and the related static signal must also be fixed
(e.g. for P0-1 `kumiho_check` → `kumiho_app_check`), otherwise the finding stays open.

## 6. Limits / notes

- This task **did not change code**; the P0/P1 items are implementation recommendations.
- No push/deploy/SSH was done; the commit is only on the local `night/slash-audit` branch.
- To delete the cron job: `hermes cron remove 9ec01d014edd`
  (the wrapper and repo files remain).
- The existing `kumiho-night-watchdog` job is independent of this task; its last run
  fails with `ImportError: RedirectRefusedError` (gateway carries an old-module warning). The slash
  supervisor is unaffected by this error because it runs with `--no-agent`.
