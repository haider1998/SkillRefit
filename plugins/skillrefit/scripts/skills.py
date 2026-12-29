"""Keep lessons working when skills change underneath them.

Skill files are only read. Lessons live in SkillRefit's own store, so an update cannot
overwrite them. What an update can do is make a lesson redundant or wrong, so each
lesson remembers the skill texts it was checked against, and in which project.
"""
import json
import os
from pathlib import Path
import time

from store import digest, words

MAX_SKILLS, MAX_BYTES = 400, 262144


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


def changed_lines(before, after, signs="+-"):
    import difflib  # Loaded only when texts differ, to keep hooks quick.
    diff = list(difflib.unified_diff(before.splitlines(), after.splitlines(), lineterm="", n=0))[2:]
    return [line[1:] for line in diff if line[0] in signs]


def added_lines(before, after):
    lines = (line.strip().lstrip("-*#>0123456789. ").strip() for line in changed_lines(before, after, "+"))
    return [line for line in lines if 15 <= len(line) <= 400]


def carry_answers(db, project, found, name, before, after):
    """Most updates never touch what a lesson is about. Only ask again when a changed line shares two words with it."""
    lines = [set(words(line)) for line in changed_lines(before, after)]
    old, new = digest(before), digest(after)
    for lesson in db.execute("SELECT id,skill,text,skill_hash FROM lessons WHERE skill!='' AND status!='retired' "
                             "AND scope IN ('global',?)", (project,)).fetchall():
        about = set(words(lesson["text"]))
        if resolve(found, lesson["skill"]) != name or any(len(about & line) >= min(2, len(about)) for line in lines):
            continue
        db.execute("INSERT OR IGNORE INTO checks SELECT lesson,project,?,result FROM checks WHERE lesson=? AND hash=? "
                   "AND (project=? OR result='keep')", (new, lesson["id"], old, project))
        if lesson["skill_hash"] == old:
            db.execute("INSERT OR IGNORE INTO checks VALUES(?,?,?,'keep')", (lesson["id"], project, new))


def tables(db):
    # base: first text seen at this path. text: latest. previous: the one before that.
    db.execute("""CREATE TABLE IF NOT EXISTS skills(name TEXT, project TEXT, path TEXT, version TEXT,
                  hash TEXT, base TEXT, text TEXT, previous TEXT, seen INTEGER,
                  PRIMARY KEY(name,project))""")
    # One review answer per lesson, project and exact skill text. A rollback simply stops matching.
    db.execute("""CREATE TABLE IF NOT EXISTS checks(lesson TEXT, project TEXT, hash TEXT, result TEXT,
                  PRIMARY KEY(lesson,project,hash))""")


def standing(db, project):
    """IDs of lessons this project's skills already cover, and of those that need a recheck here."""
    linked = db.execute("SELECT id,skill,skill_hash FROM lessons WHERE skill!='' AND status='active' "
                        "AND scope IN ('global',?)", (project,)).fetchall()
    covered, stale = set(), set()
    if not linked:
        return covered, stale
    tables(db)
    here = dict(db.execute("SELECT name,hash FROM skills WHERE project=? AND hash!=''", (project,)).fetchall())
    kept = set()
    for row in db.execute("SELECT * FROM checks"):
        if row["result"] == "keep":
            kept.add((row["lesson"], row["hash"]))  # Same text, same answer, and nothing gets hidden.
        elif row["project"] == project:
            covered.add((row["lesson"], row["hash"]))
    # The same rule as resolve(), indexed once instead of scanned per lesson.
    short, quiet = {}, set()
    for name in here:
        short.setdefault(name.split(":")[-1], []).append(name)
    for lesson in linked:
        matches = short.get(lesson["skill"], ())
        current = here.get(lesson["skill"]) or (here[matches[0]] if len(matches) == 1 else None)
        if not current:
            continue
        if (lesson["id"], current) in covered:
            quiet.add(lesson["id"])
        elif lesson["skill_hash"] not in ("", None, current) and (lesson["id"], current) not in kept:
            stale.add(lesson["id"])
    return quiet, stale


def answer(db, project, ident, skill, result):
    """Record a review against the skill text installed here. False if the skill is not installed."""
    tables(db)
    here = dict(db.execute("SELECT name,hash FROM skills WHERE project=? AND hash!=''", (project,)).fetchall())
    current = here.get(resolve(here, skill))
    if current:
        db.execute("INSERT OR REPLACE INTO checks VALUES(?,?,?,?)", (ident, project, current, result))
    return bool(current)


def uncover(db, ident, project=None):
    """Undo 'covered' in one project, or drop every answer when the lesson itself is deleted."""
    tables(db)
    if project is None:
        db.execute("DELETE FROM checks WHERE lesson=?", (ident,))
    else:
        db.execute("DELETE FROM checks WHERE lesson=? AND project=? AND result='covered'", (ident, project))


def keeps(db):
    from lessons import automatic
    return automatic(db)


def sync(db, project, add, only=None):
    """Snapshot skills, link new lessons to them, and rescue hand edits an update dropped."""
    tables(db)
    found = discover(project)
    notes = []
    # A removed skill covers nothing. Its text stays, so a later reinstall can still be compared.
    for row in db.execute("SELECT name FROM skills WHERE project=? AND hash!=''", (project,)).fetchall():
        if row["name"] not in found:
            db.execute("UPDATE skills SET hash='' WHERE name=? AND project=?", (row["name"], project))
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
            carry_answers(db, project, found, name, row["text"], text)
            db.execute("UPDATE skills SET path=?,version=?,hash=?,base=?,text=?,previous=?,seen=? "
                       "WHERE name=? AND project=?",
                       (str(path), version, current, text if moved else row["base"], text,
                        row["text"] if row["hash"] != current else row["previous"], int(time.time()),
                        name, project))
        for lesson in db.execute("SELECT id,skill FROM lessons WHERE skill!='' AND coalesce(skill_hash,'')='' "
                                 "AND status!='retired' AND scope IN ('global',?)", (project,)).fetchall():
            if resolve(found, lesson["skill"]) == name:
                db.execute("UPDATE lessons SET skill_hash=?,skill=? WHERE id=?", (current, name, lesson["id"]))
    return found, notes


def diff(db, project, name, limit=3000):
    tables(db)
    row = db.execute("SELECT * FROM skills WHERE name=? AND project=?", (name, project)).fetchone()
    if not row or not row["previous"]:
        return ""
    import difflib
    lines = difflib.unified_diff(row["previous"].splitlines(), row["text"].splitlines(),
                                 "before", "now", lineterm="", n=1)
    return "\n".join(lines)[:limit]


def hand_edits(db, project, name):
    tables(db)
    row = db.execute("SELECT * FROM skills WHERE name=? AND project=?", (name, project)).fetchone()
    return added_lines(row["base"], row["text"]) if row else []
