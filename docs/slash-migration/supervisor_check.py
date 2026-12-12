#!/usr/bin/env python3
"""Kumiho slash gecisi bagimsiz supervisor'u (salt-okunur denetim).

Ne yapar:
  * Commands/** icindeki slash (app_commands) ve prefix komutlari AST ile sayar.
  * audit-raporu.md'deki P0/P1/P2 maddelerinin kapanma durumunu okur.
  * Bilinen risk kaliplarini statik olarak yeniden kontrol eder (yetki, defer,
    guild_only, describe, sync, qualified_name, test kapsami...).
  * Sonucu docs/slash-migration/SUPERVISOR.md icindeki makine bloguna yazar
    (dosya git'te takipli degilse ~/.hermes/state altina yazar).
  * Tek ekranlik Turkce ozet basar (cron --no-agent bu cikisi teslim eder).

Kod DEGISTIRMEZ; yalnizca rapor/ durum dosyasi yazar. Ag erisimi yok.
"""
from __future__ import annotations

import argparse
import ast
import datetime as _dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

MARK_START = "<!-- SUPERVISOR:OTOMATIK:BASLANGIC -->"
MARK_END = "<!-- SUPERVISOR:OTOMATIK:BITIS -->"
STATE_DIR = Path(os.path.expanduser("~")) / ".hermes" / "state" / "kumiho-slash-supervisor"

SEV_ORDER = {"P0": 0, "P1": 1, "P2": 2}


def _git(repo: Path, *args: str) -> str:
    try:
        p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=20)
        return p.stdout.strip()
    except Exception:
        return ""


def _decorator_strings(node: ast.AST) -> list[str]:
    return [ast.unparse(d) for d in getattr(node, "decorator_list", [])]


def _call_kw(call: ast.Call, key: str):
    for k in call.keywords:
        if k.arg == key:
            try:
                return ast.literal_eval(k.value)
            except Exception:
                return ast.unparse(k.value)
    return None


def _generic_error_reply(src: str) -> bool:
    """tree.error isleyicisinde generic dal yaniti var mi?

    Spesifik CheckFailure dallari da 'is_done()' + send_message kullanir; generic
    dal eklendiginde bu kalip en az 4 kez gorunur (3 spesifik + 1 genel).
    """
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return False
    for n in ast.walk(tree):
        if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not any("tree.error" in ast.unparse(d) for d in n.decorator_list):
            continue
        hits = 0
        for sub in ast.walk(n):
            if isinstance(sub, ast.If) and "is_done()" in ast.unparse(sub.test):
                if "send_message" in ast.unparse(sub):
                    hits += 1
        return hits >= 4
    return False


def scan_commands(repo: Path) -> dict:
    cmd_dir = repo / "Commands"
    stats = {
        "files": 0, "syntax_errors": [],
        "slash_leaf": 0, "slash_groups": 0, "slash_sub": 0,
        "prefix_leaf": 0, "prefix_sub": 0, "prefix_groups": 0,
        "app_cmds": [], "prefix_check_on_app": [], "no_describe": [],
        "no_guild_only": [], "no_defer": [], "risky_pre_response_network": [],
        "no_app_check_owner": [], "hyphen_names": [], "prefix_usage_in_doc": [],
        "embed_mixed": {"embed": [], "plain": []}, "public_mutations": [],
        "cooldown_missing": [], "locale_missing": True, "tests_with_slash": 0,
        "groups_without_perm": 0, "locale_used": False,
    }
    for f in sorted(cmd_dir.rglob("*.py")):
        stats["files"] += 1
        src = f.read_text(encoding="utf-8", errors="replace")
        rel = f.relative_to(repo).as_posix()
        try:
            tree = ast.parse(src)
        except SyntaxError as e:
            stats["syntax_errors"].append(f"{rel}:{e.lineno}: {e.msg}")
            continue
        group_vars = {}
        for n in ast.walk(tree):
            if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call):
                if ast.unparse(n.value).startswith("app_commands.Group("):
                    name = ast.unparse(n.targets[0])
                    group_vars[name] = n
                    stats["slash_groups"] += 1
                    if "default_permissions" not in ast.unparse(n):
                        stats["groups_without_perm"] += 1
        prefix_groups = set()
        for n in ast.walk(tree):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for ds in _decorator_strings(n):
                    if ds.startswith("commands.group(") or ds.startswith("commands.hybrid_group("):
                        prefix_groups.add(n.name)
                        stats["prefix_groups"] += 1
        for n in ast.walk(tree):
            if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            decs = _decorator_strings(n)
            body = ast.get_source_segment(src, n) or ""
            chosen = None
            kind = None
            parent = None
            for d, ds in zip(n.decorator_list, decs):
                if ds.startswith("app_commands.command("):
                    chosen, kind = d, "slash"
                    break
                m = re.match(r"^([A-Za-z_]\w*)\.command\(", ds)
                if m and m.group(1) in group_vars:
                    chosen, kind, parent = d, "slash_sub", m.group(1)
                    break
            is_prefix_leaf = any(d.startswith("commands.command(") or d.startswith("commands.hybrid_command(") for d in decs)
            is_prefix_sub = any(re.match(r"^([A-Za-z_]\w*)\.command\(", d) and re.match(r"^([A-Za-z_]\w*)\.command\(", d).group(1) in prefix_groups for d in decs)
            if is_prefix_leaf:
                stats["prefix_leaf"] += 1
            if is_prefix_sub:
                stats["prefix_sub"] += 1
            if chosen is None:
                continue

            name = _call_kw(chosen, "name") or n.name
            if kind == "slash":
                stats["slash_leaf"] += 1
            else:
                stats["slash_sub"] += 1
            if parent:
                assign = group_vars[parent]
                assert isinstance(assign, ast.Assign) and isinstance(assign.value, ast.Call)
                gname = _call_kw(assign.value, "name") or parent
                qualified = f"{gname} {name}"
            else:
                qualified = name
            item = {"file": rel, "line": n.lineno, "name": name, "qualified": qualified,
                    "kind": kind, "params": [a.arg for a in n.args.args + n.args.kwonlyargs
                                             if a.arg not in ("self", "cls", "interaction")],
                    "embed": bool(re.search(r"discord\.Embed\(|Embed\(", body)),
                    "ephemeral": bool(re.search(r"ephemeral\s*=\s*True", body)),
                    "defer": bool(re.search(r"\.defer\(", body)),
                    "describe": any(d.startswith("app_commands.describe") for d in decs),
                    "choices": any(d.startswith("app_commands.choices") for d in decs),
                    "app_check": any("kumiho_app_check" in d for d in decs),
                    "prefix_check": any(re.search(r"\bkumiho_check\b", d) for d in decs),
                    "guild_only": "guild_only" in " ".join(decs),
                    "default_perm": any("default_permissions" in d for d in decs),
                    "cooldown": any("checks.cooldown" in d or "cooldown" in d.lower() for d in decs),
                    }
            stats["app_cmds"].append(item)
            if item["prefix_check"]:
                stats["prefix_check_on_app"].append(item)
            if not item["describe"]:
                stats["no_describe"].append(item)
            if not item["guild_only"]:
                stats["no_guild_only"].append(item)
            if not item["defer"]:
                stats["no_defer"].append(item)
            if not item["app_check"] and not item["prefix_check"] and not item["default_perm"]:
                stats["no_app_check_owner"].append(item)
            if "-" in name:
                stats["hyphen_names"].append(item)
            doc = ast.get_docstring(n) or ""
            if "{prefix}" in doc:
                stats["prefix_usage_in_doc"].append(item)
            if "_localizations" in body:
                stats["locale_used"] = True
            (stats["embed_mixed"]["embed"] if item["embed"] else stats["embed_mixed"]["plain"]).append(item)
            # yanit: herhangi bir send_message ephemeral olmadan cagriliyorsa public
            if re.search(r"(ekle|kaldir|sil|kapat|ac)$", name):
                for c in ast.walk(n):
                    if isinstance(c, ast.Call) and ast.unparse(c.func).endswith("send_message"):
                        eph = any(k.arg == "ephemeral" and getattr(k.value, "value", False) is True for k in c.keywords)
                        if not eph and item not in stats["public_mutations"]:
                            stats["public_mutations"].append(item)
            if not item["cooldown"]:
                stats["cooldown_missing"].append(item)
            # riskli yol: son yanittan once kanal/thread/ag cagrisi
            resp_hits = list(re.finditer(r"interaction\.(response|followup)\.", body))
            net = re.search(r"(channel\.send\(|create_thread\(|\.create_|\.edit\(|\.delete\()", body)
            if net and resp_hits and net.start() < resp_hits[-1].start():
                stats["risky_pre_response_network"].append(item)
    # sinyal tabanli ek kontroller
    main_src = (repo / "main.py").read_text(encoding="utf-8", errors="replace") if (repo / "main.py").exists() else ""
    checks_src = (repo / "core" / "checks.py").read_text(encoding="utf-8", errors="replace") if (repo / "core" / "checks.py").exists() else ""
    stats["startup_sync"] = bool(re.search(r"tree\.sync\(", main_src))
    stats["qualified_name_used"] = "interaction.command.qualified_name" in checks_src
    stats["app_error_generic_reply"] = _generic_error_reply(main_src)
    tests_dir = repo / "tests"
    stats["tests_with_slash"] = sum(
        1 for t in tests_dir.glob("*.py") if "app_commands" in t.read_text(encoding="utf-8", errors="replace")
    ) if tests_dir.exists() else 0
    return stats


def _fmt_list(items, limit=6):
    names = ", ".join(f"/{i['qualified']}" if i["kind"] != "prefix" else i["qualified"] for i in items[:limit])
    return names + (f" (+{len(items) - limit})" if len(items) > limit else "")


def build_findings(s: dict) -> list[dict]:
    f = []
    def add(fid, sev, title, count, detail):
        f.append({"id": fid, "sev": sev, "title": title, "count": count, "detail": detail, "open": count > 0})

    add("P0-1", "P0", "Slash komutlarda prefix check (kumiho_check) — yetki denetimi olu",
        len(s["prefix_check_on_app"]),
        _fmt_list(s["prefix_check_on_app"]) or "yok")
    add("P0-2", "P0", "Acilista tree.sync() yok (slash komutlar bayat kalabilir)",
        0 if s["startup_sync"] else 1,
        "main.py'de tree.sync() bulundu" if s["startup_sync"] else "main.py setup_hook/on_ready icinde tree.sync() yok; yalniz f.sync")
    add("P1-1", "P1", "defer yok / yanit oncesi ag cagrisi (3 sn riski)",
        len(s["no_defer"]),
        f"defer yok: {len(s['no_defer'])}/{len(s['app_cmds'])}; riskli yol: {_fmt_list(s['risky_pre_response_network']) or 'yok'}")
    add("P1-2", "P1", "guild_only yok (DM'de hatali davranis)",
        len(s["no_guild_only"]), _fmt_list(s["no_guild_only"]) or "yok")
    add("P1-3", "P1", "Parametre aciklamasi (app_commands.describe) eksik",
        len(s["no_describe"]), _fmt_list(s["no_describe"]) or "yok")
    add("P1-4", "P1", "Izin anahtari leaf name (qualified_name kullanilmiyor)",
        0 if s["qualified_name_used"] else 1,
        "checks.py qualified_name kullaniyor" if s["qualified_name_used"] else "core/checks.py interaction.command.name kullaniyor; /yetki ekle ve /panel-yetki ekle cakisir")
    add("P1-5", "P1", "Genel app command hatasinda kullaniciya yanit yok",
        0 if s["app_error_generic_reply"] else 1,
        "generic dal yanitliyor" if s["app_error_generic_reply"] else "main.py on_app_command_error yalniz log yaziyor")
    add("P2-1", "P2", "Yanit bicimi tutarsiz (embed / duz metin)",
        min(len(s["embed_mixed"]["embed"]), len(s["embed_mixed"]["plain"])),
        f"embed: {len(s['embed_mixed']['embed'])} · duz metin: {len(s['embed_mixed']['plain'])}")
    add("P2-2", "P2", "Yonetici mutasyonlari public (ephemeral degil)",
        len(s["public_mutations"]), _fmt_list(s["public_mutations"]) or "yok")
    add("P2-3", "P2", "Isim/docstring kurali (hyphen-underscore, {prefix} kullanimi)",
        len(s["hyphen_names"]) + len(s["prefix_usage_in_doc"]),
        f"hyphen: {_fmt_list(s['hyphen_names']) or 'yok'}; doc'ta {{prefix}}: {_fmt_list(s['prefix_usage_in_doc']) or 'yok'}")
    add("P2-4", "P2", "Grup duzeyinde default_permissions yok",
        s["groups_without_perm"], f"{s['groups_without_perm']}/{s['slash_groups']} grup izinsiz")
    add("P2-5", "P2", "Prefix/slash cift bakim riski (envanter farki)",
        1 if s["prefix_leaf"] + s["prefix_sub"] > (s["slash_leaf"] + s["slash_sub"]) * 2 else 0,
        f"prefix {s['prefix_leaf']}+{s['prefix_sub']} · slash {s['slash_leaf']}+{s['slash_sub']}")
    add("P2-6", "P2", "Slash regresyon testi yok",
        0 if s["tests_with_slash"] else 1,
        f"app_commands gecen test dosyasi: {s['tests_with_slash']}")
    add("P2-7", "P2", "Slash komutlarda cooldown yok",
        len(s["cooldown_missing"]), _fmt_list(s["cooldown_missing"]) or "yok")
    add("P2-8", "P2", "Yerellestirme (locale) yok",
        0 if s["locale_used"] else 1,
        "name_localizations kullaniliyor" if s["locale_used"] else "name_localizations/description_localizations yok (TR-only)")
    add("KIRIK", "P0", "Syntax hatasi (komut dosyasi parse edilemiyor)",
        len(s["syntax_errors"]), "; ".join(s["syntax_errors"]) or "yok")
    return f


def audit_progress(repo: Path) -> dict:
    doc = repo / "docs" / "slash-migration" / "audit-raporu.md"
    if not doc.exists():
        return {"total": 0, "closed": 0, "open_ids": [], "missing": True}
    txt = doc.read_text(encoding="utf-8", errors="replace")
    items = re.findall(r"^\s*-\s*\[( |x|X)\]\s*(P\d-\d+|[A-Z]+-\d+)", txt, re.M)
    closed = [i for st, i in items if st.lower() == "x"]
    open_ids = [i for st, i in items if st.lower() != "x"]
    return {"total": len(items), "closed": len(closed), "open_ids": open_ids, "missing": False}


def render_block(stats, findings, progress, meta) -> str:
    lines = [MARK_START, f"### Otomatik durum — {meta['now']}", ""]
    lines.append(f"- **Dal / denetim anındaki HEAD:** `{meta['branch']}` @ `{meta['head']}` · kirli dosya: {meta['dirty']}")
    lines.append(f"- **Envanter:** slash {stats['slash_leaf']} komut + {stats['slash_sub']} alt komut + {stats['slash_groups']} grup · "
                 f"prefix {stats['prefix_leaf']} komut + {stats['prefix_sub']} alt komut ({stats['prefix_groups']} grup)")
    if progress["missing"]:
        lines.append("- **Denetim raporu:** `docs/slash-migration/audit-raporu.md` bulunamadi")
    else:
        lines.append(f"- **Denetim ilerlemesi:** {progress['closed']}/{progress['total']} madde kapali")
        if progress["open_ids"]:
            lines.append(f"- **Acik maddeler:** {', '.join(progress['open_ids'])}")
    open_f = [x for x in findings if x["open"]]
    lines.append(f"- **Acik bulgu:** {len(open_f)} (P0:{sum(1 for x in open_f if x['sev']=='P0')} "
                 f"P1:{sum(1 for x in open_f if x['sev']=='P1')} P2:{sum(1 for x in open_f if x['sev']=='P2')})")
    lines.append("")
    lines.append("| ID | Öncelik | Durum | Bulgu | Ölçüm |")
    lines.append("|---|---|---|---|---|")
    for x in sorted(findings, key=lambda z: (SEV_ORDER.get(z["sev"], 9), z["id"])):
        status = "❌ açık" if x["open"] else "✅ kapalı"
        detail = x["detail"].replace("|", "\\|")
        lines.append(f"| {x['id']} | {x['sev']} | {status} | {x['title']} | {detail} |")
    if meta.get("delta"):
        lines.append("")
        lines.append(f"- **Değişim (önceki çalışmaya göre):** {meta['delta']}")
    lines.append("")
    lines.append(f"_Son çalışma: {meta['now']} · supervisor v{meta['version']} · salt-okunur_")
    lines.append(MARK_END)
    return "\n".join(lines)


def update_doc(repo: Path, block: str) -> tuple[Path, bool]:
    doc = repo / "docs" / "slash-migration" / "SUPERVISOR.md"
    tracked = _git(repo, "ls-files", "--error-unmatch", "docs/slash-migration/SUPERVISOR.md")
    target = doc if (doc.exists() and tracked) else STATE_DIR / "SUPERVISOR.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        old = target.read_text(encoding="utf-8", errors="replace")
        if MARK_START in old and MARK_END in old:
            new = re.sub(re.escape(MARK_START) + r".*?" + re.escape(MARK_END), block, old, flags=re.S)
        else:
            new = old.rstrip() + "\n\n" + block + "\n"
    else:
        new = block + "\n"
    tmp = target.with_suffix(".tmp")
    tmp.write_text(new, encoding="utf-8")
    tmp.replace(target)
    return target, target == doc


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.environ.get("KUMIHO_REPO", "."))
    ap.add_argument("--update", action="store_true", help="SUPERVISOR.md durum blogunu guncelle")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    if not (repo / "Commands").is_dir():
        print(f"SUPERVISOR HATA: {repo} icinde Commands/ yok")
        return 2

    now = _dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    stats = scan_commands(repo)
    findings = build_findings(stats)
    progress = audit_progress(repo)
    meta = {"now": now, "branch": _git(repo, "rev-parse", "--abbrev-ref", "HEAD") or "?",
            "head": _git(repo, "rev-parse", "--short", "HEAD") or "?",
            "dirty": len([l for l in _git(repo, "status", "--porcelain").splitlines() if l.strip()]),
            "version": "1.0"}

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    state_path = STATE_DIR / "state.json"
    prev = {}
    if state_path.exists():
        try:
            prev = json.loads(state_path.read_text(encoding="utf-8"))
        except Exception:
            prev = {}
    prev_map = {x["id"]: x["open"] for x in prev.get("findings", [])}
    delta = []
    for x in findings:
        if x["id"] in prev_map and prev_map[x["id"]] != x["open"]:
            delta.append(f"{x['id']} {'açıldı' if x['open'] else 'kapandı'}")
    meta["delta"] = ", ".join(delta) if delta else "değişiklik yok"
    state_path.write_text(json.dumps({"ts": now, "meta": meta, "findings": findings,
                                      "stats": {k: v for k, v in stats.items() if not isinstance(v, list)},
                                      "progress": progress}, ensure_ascii=False, indent=1), encoding="utf-8")

    block = render_block(stats, findings, progress, meta)
    if args.update:
        target, in_repo = update_doc(repo, block)
    else:
        target, in_repo = None, False

    if args.json:
        print(json.dumps({"meta": meta, "findings": findings, "progress": progress}, ensure_ascii=False, indent=1))
    else:
        open_f = [x for x in findings if x["open"]]
        p0 = [x["id"] for x in open_f if x["sev"] == "P0"]
        p1 = [x["id"] for x in open_f if x["sev"] == "P1"]
        print(f"[slash-supervisor] {now} · {meta['branch']}@{meta['head']} · "
              f"slash {stats['slash_leaf']} komut + {stats['slash_sub']} alt + {stats['slash_groups']} grup · "
              f"prefix {stats['prefix_leaf']}+{stats['prefix_sub']}")
        print(f"[slash-supervisor] denetim: {progress['closed']}/{progress['total']} kapalı · "
              f"açık bulgu {len(open_f)} · P0: {', '.join(p0) or '-'} · P1: {', '.join(p1) or '-'}")
        if stats["syntax_errors"]:
            print("[slash-supervisor] KIRIK: " + "; ".join(stats["syntax_errors"]))
        if meta["delta"] != "değişiklik yok":
            print("[slash-supervisor] değişim: " + meta["delta"])
        if args.update:
            print(f"[slash-supervisor] durum dosyası: {target}" + ("" if in_repo else " (repo dışı fallback)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
