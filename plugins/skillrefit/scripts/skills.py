"""Keep lessons working when skills change underneath them.

Skill files are only read. Lessons live in SkillRefit's own store, so an update cannot
overwrite them. What an update can do is make a lesson redundant or wrong, so each
lesson remembers the skill text it was checked against.
"""
import difflib
import json
import os
from pathlib import Path
import time

from store import digest

MAX_SKILLS, MAX_BYTES = 400, 65536


def config_dir():
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def discover(project):
    """Installed skills visible from this project, by name. Plugin skills are 'plugin:skill'."""
    found = {}

    def scan(folder, prefix="", version=""):
        if not folder.is_dir():
            return
        for entry in sorted(folder.iterdir()):
            if len(found) >= MAX_SKILLS:
                return
            path = entry / "SKILL.md"
            if path.is_file() and path.stat().st_size <= MAX_BYTES:
                found.setdefault(prefix + entry.name, (path, version))

    for root in (Path(project) / ".claude", Path(project) / ".agents", config_dir(), Path.home() / ".agents"):
        scan(root / "skills")
    registry = config_dir() / "plugins/installed_plugins.json"
    try:
        plugins = json.loads(registry.read_text(encoding="utf-8"))["plugins"]
        for ident, installs in plugins.items():
            here = [i for i in installs
                    if not i.get("projectPath") or Path(i["projectPath"]) == Path(project)]
            if here:
                # A project install wins over the user-wide one.
                best = sorted(here, key=lambda i: bool(i.get("projectPath")))[-1]
                scan(Path(best["installPath"]) / "skills", ident.split("@")[0] + ":",
                     str(best.get("version", "")))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass  # An unfamiliar registry layout means no plugin skills, never a failure.
    return found


def resolve(found, name):
    """A short name matches a plugin skill only when exactly one plugin provides it."""
    if name in found:
        return name
    matches = [full for full in found if full.split(":")[-1] == name]
    return matches[0] if len(matches) == 1 else None


def added_lines(before, after):
    out = []
    for line in difflib.unified_diff(before.splitlines(), after.splitlines(), lineterm="", n=0):
        if line.startswith("+") and not line.startswith("+++"):
            text = line[1:].strip().lstrip("-*#>0123456789. ").strip()
            if 15 <= len(text) <= 400:
                out.append(text)
    return out


def tables(db):
    # base: first text seen at this path. text: latest. previous: the one before that.
    db.execute("""CREATE TABLE IF NOT EXISTS skills(name TEXT, project TEXT, path TEXT, version TEXT,
                  hash TEXT, base TEXT, text TEXT, previous TEXT, seen INTEGER,
                  PRIMARY KEY(name,project))""")


def keeps(db):
    from lessons import automatic
    return automatic(db)


def sync(db, project, add, only=None):
    """Snapshot skills, flag lessons whose skill changed, and rescue hand edits an update dropped."""
    tables(db)
    found = discover(project)
    notes = []
    names = [resolve(found, only)] if only else list(found)
    for name in filter(None, names):
        path, version = found[name]
        text = path.read_text(encoding="utf-8", errors="replace")
        current = digest(text)
        row = db.execute("SELECT * FROM skills WHERE name=? AND project=?", (name, project)).fetchone()
        if not row:
            db.execute("INSERT INTO skills VALUES(?,?,?,?,?,?,?,?,?)",
                       (name, project, str(path), version, current, text, text, "", int(time.time())))
        elif row["hash"] != current or row["path"] != str(path):
            moved = row["path"] != str(path)
            if moved:
                # A new version folder. Lines added by hand to the old copy would be lost here.
                lost = [line for line in added_lines(row["base"], row["text"]) if line not in text]
                # The user already had these lines in effect, so keeping them changes nothing for them.
                keep = keeps(db)
                rescued = [add(db, line, "global", name, "", "agent", "active" if keep else None, kind="rule", cues=name)
                           for line in lost[:10]]
                if any(rescued):
                    notes.append(f"An update to {name} dropped {len(list(filter(None, rescued)))} line(s) "
                                 "added by hand. " + ("SkillRefit kept them as lessons." if keep
                                                      else "They are saved as pending lessons."))
            db.execute("UPDATE skills SET path=?,version=?,hash=?,base=?,text=?,previous=?,seen=? "
                       "WHERE name=? AND project=?",
                       (str(path), version, current, text if moved else row["base"], text,
                        row["text"] if row["hash"] != current else row["previous"], int(time.time()),
                        name, project))
        for lesson in db.execute("SELECT id,skill,skill_hash,scope FROM lessons WHERE skill!='' "
                                 "AND status!='retired' AND scope IN ('global',?)", (project,)).fetchall():
            if resolve(found, lesson["skill"]) != name:
                continue
            if not lesson["skill_hash"]:
                db.execute("UPDATE lessons SET skill_hash=?,skill=? WHERE id=?", (current, name, lesson["id"]))
            else:
                db.execute("UPDATE lessons SET stale=? WHERE id=?",
                           (int(lesson["skill_hash"] != current), lesson["id"]))
    return found, notes


def diff(db, project, name, limit=3000):
    tables(db)
    row = db.execute("SELECT * FROM skills WHERE name=? AND project=?", (name, project)).fetchone()
    if not row or not row["previous"]:
        return ""
    lines = difflib.unified_diff(row["previous"].splitlines(), row["text"].splitlines(),
                                 "before", "now", lineterm="", n=1)
    return "\n".join(lines)[:limit]


def hand_edits(db, project, name):
    tables(db)
    row = db.execute("SELECT * FROM skills WHERE name=? AND project=?", (name, project)).fetchone()
    return added_lines(row["base"], row["text"]) if row else []
