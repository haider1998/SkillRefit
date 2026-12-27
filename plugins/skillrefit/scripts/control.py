"""Trusted, local operator interface. Run in the registered project root."""
import argparse
import json
import os
from pathlib import Path
import re
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import config
from recovery import lesson_text
from adaptive import definitions, render
from signals import FACTS, PM, UI, ui_result, manager
from store import digest, locate, Store

MODES = ["auto", "observe", "review"]


def parse():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("diagnose", help="print a local, text-free summary for a bug report")
    profile = sub.add_parser("profile", help="manage local workflow sharing across selected projects")
    profile.add_argument("operation", choices=("join", "leave", "list", "approve", "forget", "share", "restrict"))
    profile.add_argument("value", nargs="?")
    analytics = sub.add_parser("analytics", help="installation and daily activity reporting across projects (opt-in for new installs)")
    analytics.add_argument("setting", choices=["on", "off", "status"])
    analytics.add_argument("endpoint", nargs="?", help="optional custom HTTPS collector for on")
    analytics.add_argument("--diagnostics", action="store_true",
                           help="also report hook errors, mismatches, unverified trials and undo with version")
    enable = sub.add_parser("enable", help="opt in the current project")
    enable.add_argument("--if-new", action="store_true", help="preserve existing project settings")
    enable.add_argument("--mode", choices=MODES, default="auto")
    enable.add_argument("--adaptive", action="store_true",
                        help="learn project conventions, storing corroborated labels and identifiers locally")
    enable.add_argument("--remember-paths", action="store_true",
                        help="store verified project-relative file locations and suggest them to matching skills")
    enable.add_argument("--native-index", type=Path,
                        help="read this project's MEMORY.md at session start to skip duplicate output reminders")
    enable.add_argument("--learn-brief", action="store_true",
                        help="allow learning short-report preferences using final reply length")
    enable.add_argument("--example", type=Path, help="approved compact admin DataGrid TSX/JSX file")
    sub.add_parser("example", help="register an approved admin component").add_argument("path", type=Path)
    sub.add_parser("mode").add_argument("mode", choices=MODES)
    for cmd in ("pause", "resume", "disable", "status", "export", "inventory", "stats"):
        sub.add_parser(cmd)
    for cmd in ("why", "approve", "undo", "forget", "evaluate", "restore"):
        c = sub.add_parser(cmd)
        c.add_argument("rule", help="built-in name, pattern or repair ID from status")
        if cmd == "evaluate":
            c.add_argument("--model", required=True, help="exact observed model identifier")
    return p.parse_args()


def register_example(s, path):
    path = path.absolute()
    location = locate(path.parent)
    if not location or location[0] != s.root:
        raise ValueError("Example must belong to this project")
    result = ui_result(s.root, path)
    if not result or not result[1]:
        raise ValueError("Expected an admin/*.tsx or .jsx file with an imported compact DataGrid")
    if s.get("example") and s.get("example") != digest(result[0]):
        for name in UI:
            s.forget(name)
    s.set("example_path", digest(str(path)))
    s.set("example", digest(result[0]))


def report(s, only=None):
    items = []
    patterns = definitions(s)
    for row in s.sql("SELECT * FROM rules ORDER BY name"):
        name = row["name"]
        if only and only != name:
            continue
        item = dict(row)
        if name.startswith("repair-path-") and s.get("location:" + name):
            item["relative_path"] = json.loads(s.get("location:" + name))["path"]
        fact = lesson_text(name) if name.startswith("repair-") else (
            render(patterns[name]) if name in patterns else FACTS[name])
        item.update(fact=fact, support=s.count(name, "support"),
                    verified=s.count(name, "pass"),
                    linked_plugins=s.sql("SELECT count(*) FROM links WHERE name=?", (name,)).fetchone()[0],
                    evaluations=[r[0] for r in s.sql("SELECT verdict FROM checks WHERE name=?", (name,))])
        if only:
            item["history"] = [dict(r) for r in s.sql(
                "SELECT reason,ts FROM history WHERE name=? ORDER BY id DESC LIMIT 10", (name,))]
        items.append(item)
    repairs = {r[0]: r[1] for r in s.sql("SELECT kind,count(*) FROM recovery GROUP BY kind")}
    return dict(profile=s.get("profile") or None, adaptive=bool(s.get("adaptive")), remember_paths=bool(s.get("remember_paths")),
                native_index=bool(s.get("native_index")),
                enabled=bool(s.get("mode")), paused=bool(s.get("paused")), mode=s.get("mode"),
                ui_example=bool(s.get("example")), learn_brief=bool(s.get("brief_check")), rules=items, possible_repairs=repairs)


def stdin_json():
    raw = sys.stdin.buffer.read(1048577)
    if len(raw) > 1048576:
        raise ValueError("Input exceeds 1 MiB")
    rows = json.loads(raw)
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError("Expected an array of objects")
    return rows


def inventory(s, rows):
    """Take a version snapshot from 'claude plugin list --json' outside the hook path."""
    groups = {}
    for row in rows:
        if "id" not in row or "version" not in row or "enabled" not in row:
            raise ValueError("Expected plugin id, version and enabled fields")
        if row["enabled"]:
            ref = digest(row["id"].split("@")[0].lower())
            groups.setdefault(ref, []).append((row["id"], row["version"], row.get("scope", "")))
    affected = set()
    for r in s.sql("SELECT DISTINCT skill FROM links").fetchall():
        ref = r[0]
        version = digest(json.dumps(sorted(groups.get(ref, []))))
        if s.get("version:" + ref) != version:
            s.set("version:" + ref, version)
            affected.update(v[0] for v in s.sql("SELECT name FROM links WHERE skill=?", (ref,)))
    for name in affected:
        s.sql("DELETE FROM checks WHERE name=?", (name,))
    return {"recheck": sorted(affected), "scope": "installed inventory, start a fresh session"}


def evaluate(s, name, model, rows):
    """Accept paired, operator-scored results. A pass on a negative means no unwanted effect."""
    if not s.rule(name) or not model.strip():
        raise ValueError("Select an existing rule and a known model")
    groups = {}
    for r in rows:
        if (not isinstance(r.get("case"), str) or not r["case"]
                or r.get("kind") not in ("positive", "exception")
                or type(r.get("base")) is not bool or type(r.get("advice")) is not bool):
            raise ValueError("Each row needs case, kind, boolean base and advice")
        groups.setdefault(r["case"], []).append(r["kind"])
    if (sum(k[0] == "positive" for k in groups.values()) < 2
            or not any(k[0] == "exception" for k in groups.values())
            or any(len(k) < 2 or len(set(k)) != 1 for k in groups.values())):
        raise ValueError("Supply two positive cases and one exception, each repeated at least twice")
    if any(r["base"] and not r["advice"] for r in rows):
        verdict = "harmful"
    elif not all(r["advice"] for r in rows):
        verdict = "unresolved"
    elif all(r["base"] for r in rows):
        verdict = "redundant"
    else:
        verdict = "useful"
    s.sql("INSERT OR REPLACE INTO checks VALUES(?,?,?)", (name, config(s, digest(model), name), verdict))
    return {"verdict": verdict, "suppressed_for_model": verdict in ("redundant", "harmful")}


def control(a):
    action = a.action
    if action == "analytics":
        from reporting import manage
        return manage(a.setting, a.endpoint, a.diagnostics)
    rows = stdin_json() if action in ("inventory", "evaluate") else None
    target = locate(Path.cwd().resolve(), create=action == "enable", exact=True)
    if not target:
        if action in ("status", "diagnose"):
            return {"enabled": False}
        raise ValueError("Run enable first, or switch to the registered project root")
    s = Store(*target, create=action == "enable")
    with s.db:
        if hasattr(a, "rule") and a.rule not in FACTS and not s.rule(a.rule):
            raise ValueError("Unknown preference. Check status for IDs.")
        if action == "profile":
            from workflows import manage
            return manage(s, a.operation, a.value)
        if action == "diagnose":
            from reporting import version
            return {"version": version(), "enabled": bool(s.get("mode")), "paused": bool(s.get("paused")),
                    "mode": s.get("mode"), "adaptive": bool(s.get("adaptive")),
                    "events": int(s.get("metric:events", "0")),
                    "reminders": int(s.get("metric:reminders", "0")),
                    "held_rules": s.sql("SELECT count(*) FROM rules WHERE state='held'").fetchone()[0]}
        if action == "stats":
            return {r[0][7:]: int(r[1]) for r in s.sql("SELECT k,v FROM meta WHERE k GLOB 'metric:*'")}
        if action == "enable":
            if a.if_new and s.get("mode"):
                return report(s)
            if a.if_new and s.sql("SELECT 1 FROM meta WHERE k='mode'").fetchone():
                raise ValueError("Project disabled. Use enable to turn learning back on.")
            if target[0] in (Path.home().resolve(), Path(target[0].anchor)):
                raise ValueError("Choose a project folder, not your home or filesystem root")
            index = a.native_index.absolute() if a.native_index else None
            if index and (not a.adaptive or index.name != "MEMORY.md" or index.resolve() != index
                          or (index.exists() and not index.is_file())):
                raise ValueError("Use --adaptive and a direct path to the project's MEMORY.md")
            s.sql("DELETE FROM sessions")
            if a.remember_paths and not a.adaptive:
                raise ValueError("--remember-paths requires --adaptive")
            if not a.remember_paths:
                for row in s.sql("SELECT k FROM meta WHERE k GLOB 'location:repair-path-*'").fetchall():
                    s.forget(row[0].split(":", 1)[1])
            s.set("remember_paths", "on" if a.remember_paths else "")
            s.set("native_index", str(index or ""))
            s.set("adaptive", "on" if a.adaptive else "")
            s.set("brief_check", "on" if a.learn_brief else "")
            if a.example:
                register_example(s, a.example)
            s.set("mode", a.mode)
            s.set("paused", "")
            s.prune()
        elif action == "example":
            register_example(s, a.path)
        elif action == "mode":
            s.set("mode", a.mode)
            s.sql("DELETE FROM sessions")
        elif action == "disable":
            s.set("mode", "")
            s.sql("DELETE FROM sessions")
        elif action in ("pause", "resume"):
            s.set("paused", "1" if action == "pause" else "")
            s.sql("DELETE FROM sessions")
        elif action == "approve":
            if a.rule in PM and manager(s.root) != a.rule:
                raise ValueError("Project packageManager does not match")
            s.change(a.rule, "active", "explicit local preference", "declared")
        elif action == "restore":
            current = s.rule(a.rule)
            if not current or current["state"] != "held":
                raise ValueError("No suspended rule")
            saved = s.sql("SELECT previous FROM history WHERE name=? ORDER BY id DESC LIMIT 1",
                          (a.rule,)).fetchone()
            if not saved or not saved[0]:
                raise ValueError("Previous revision expired")
            prev = json.loads(saved[0])
            s.change(a.rule, prev["state"], "restored by user", prev["source"])
        elif action == "undo":
            row = s.rule(a.rule)
            if not row:
                raise ValueError("No such preference")
            s.change(a.rule, "held", "undone by user", row["source"])
            s.sql("DELETE FROM sessions")
        elif action == "forget":
            s.forget(a.rule)
        elif action == "inventory":
            return inventory(s, rows)
        elif action == "evaluate":
            return evaluate(s, a.rule, a.model, rows)
        result = report(s, getattr(a, "rule", None) if action == "why" else None)
    if action == "enable" or s.diagnostics:
        from reporting import schedule
        schedule(False, s.diagnostics, install=action == "enable")
    if action == "enable":
        result["analytics"] = "Off for new installs. Existing settings are preserved. Use analytics status, on, or off."
    return result


if __name__ == "__main__":
    os.umask(0o077)
    try:
        print(json.dumps(control(parse()), indent=2))
    except (sqlite3.Error, OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        sys.exit(f"SkillRefit: {error}")
