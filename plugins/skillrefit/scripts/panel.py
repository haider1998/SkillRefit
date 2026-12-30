"""What the lessons panel (hooks/panel.tsx) reads and changes. One JSON request in, the new state out.

Only a person's click or typing in the panel runs this, so what arrives counts as theirs. It uses the same
checks as every other way to save a lesson. Request text comes on stdin, never as an argument.
"""
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lessons
import skills

REFUSED = ("Not saved. A lesson needs 1 to 400 characters, must not repeat another one, and cannot ask Claude to "
           "ignore instructions or switch off a protection.")
MISSING = "That lesson is gone. It may have changed in another session."
TABLES = ("lessons", "links", "usage", "checks")


def plain(text):
    """Lessons can hold text a tool printed. Control characters would garble the screen."""
    return "".join(c if c.isprintable() else " " for c in text or "")


def state(db, project):
    import judge
    today = int(time.time() // 86400)
    # Usage of the last 7 days, the last day and the number of projects, in one pass.
    used = {r["lesson"]: r for r in db.execute(
        "SELECT lesson,max(day) last,count(DISTINCT project) projects,sum(CASE WHEN day>? THEN n ELSE 0 END) week "
        "FROM usage GROUP BY lesson", (today - 7,))}
    covered = skills.standing(db, project)[0]
    rows = []
    for row in db.execute("SELECT * FROM lessons WHERE scope IN ('global',?) ORDER BY created DESC,rowid DESC",
                          (project,)):
        use = used.get(row["id"])
        rows.append({"id": row["id"], "text": plain(row["text"]), "status": row["status"], "kind": row["kind"],
                     "here": row["scope"] != "global", "source": row["source"], "tool": plain(row["tool"]),
                     "skills": [plain(name) for name in lessons.linked(db, row["id"])], "always": bool(row["always"]),
                     "covered": row["id"] in covered, "uses": row["uses"], "helped": row["helped"],
                     "harmed": row["harmed"], "week": use["week"] if use else 0,
                     "projects": use["projects"] if use else 0,
                     "last": today - use["last"] if use else None})
    since = db.execute("SELECT min(day) FROM usage").fetchone()[0]
    elsewhere = db.execute("SELECT count(*) FROM lessons WHERE scope NOT IN ('global',?)", (project,)).fetchone()[0]
    return {"on": not (os.environ.get("SKILLREFIT_OFF") == "1" or lessons.switched_off(Path.cwd())),
            "judge": judge.enabled(db), "project": plain(Path(project).name), "elsewhere": elsewhere,
            "since": None if since is None else today - since, "lessons": rows}


def owned(db, ident, project):
    return db.execute("SELECT * FROM lessons WHERE id=? AND scope IN ('global',?)", (ident, project)).fetchone()


def activated(db, ident, project):
    skills.uncover(db, ident, project)
    replaced = lessons.supersede(db, ident)[0]
    return "".join(f" It replaces: {plain(old['text'])}" for old in replaced)


def change(db, project, ask):
    """Returns (message, went well, what undo needs)."""
    do, ident = ask.get("do"), str(ask.get("id", ""))
    text, scope = str(ask.get("text", "")), project if ask.get("here") else "global"
    if do == "add":
        ident = lessons.add(db, text, scope, source="user")
        if not ident:
            return REFUSED, False, None
        return "Saved. Claude uses it from now on." + activated(db, ident, project), True, None
    if do == "restore":
        return restore(db, project, ask.get("undo"))
    if not owned(db, ident, project):
        return MISSING, False, None
    if do == "edit":
        new = lessons.edit(db, ident, text, scope)
        return ("Saved." + activated(db, new, project), True, None) if new else (REFUSED, False, None)
    if do == "approve":
        db.execute("UPDATE lessons SET status='active',harmed=0 WHERE id=?", (ident,))
        return "Claude uses it from now on." + activated(db, ident, project), True, None
    if do == "forget":
        undo = {table: [dict(r) for r in db.execute(
            f"SELECT * FROM {table} WHERE {'id' if table == 'lessons' else 'lesson'}=? ORDER BY rowid", (ident,))]
            for table in TABLES}
        lessons.forget(db, ident)
        return "Forgotten.", True, undo
    raise ValueError("Unknown request")


def restore(db, project, undo):
    """Put back exactly what `forget` handed out."""
    row = undo["lessons"][0]
    if row["scope"] not in ("global", project) or db.execute(
            "SELECT 1 FROM lessons WHERE id=?", (row["id"],)).fetchone():
        return "It could not be brought back.", False, None
    for table in TABLES:
        columns = [r["name"] for r in db.execute(f"PRAGMA table_info({table})")]
        for saved in undo[table]:
            db.execute(f"INSERT INTO {table}({','.join(columns)}) VALUES({','.join('?' * len(columns))})",
                       [saved.get(name) for name in columns])
    return "Restored.", True, None


def main(ask):
    db = lessons.connect()
    try:
        db.execute("PRAGMA busy_timeout=3000")  # A person is waiting, and a hook may be writing.
        skills.tables(db)
        project, answer = lessons.project_of(Path.cwd()), {}
        if ask.get("do"):
            with db:
                message, ok, undo = change(db, project, ask)
            answer = {"message": message, "ok": ok, "undo": undo}
        return {**answer, **state(db, project)}
    finally:
        db.close()


if __name__ == "__main__":
    os.umask(0o077)
    try:
        print(json.dumps(main(json.loads(sys.stdin.buffer.read(262145) or b"{}"))))
    except Exception as error:
        sys.exit(f"SkillRefit: {error}")
