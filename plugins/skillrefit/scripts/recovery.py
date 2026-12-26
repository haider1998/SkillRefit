"""Bounded recovery. Only explicitly enabled projects may save relative locations."""
import json
import re

from signals import manager, read_small, test_kind
from store import digest, locate

EDIT_LESSON = ("A previous edit with this skill failed on stale or ambiguous content. "
               "Before editing, check the current file and choose a unique match.")
PATH_LESSON = ("A previous task with this skill found the file in a different folder. "
               "Check the project tree before assuming a path.")
MAX_LESSONS = 32


def lesson_id(route, kind="edit"):
    return "repair-" + kind + "-" + route[:20]


def lesson_text(name):
    return PATH_LESSON if name.startswith("repair-path-") else EDIT_LESSON


def target(store, data):
    path = store.root / data.get("file_path", "")
    if (".." in path.parts or not path.is_relative_to(store.root) or path.resolve() != path
            or not path.is_file() or ".git" in path.relative_to(store.root).parts):
        return
    scope = locate(path.parent)
    if scope and scope[0] == store.root:
        return path


def location(store, path):
    """Only ordinary project files. Keep paths out of the model unless explicitly enabled."""
    if not store.get("remember_paths"):
        return
    relative = path.relative_to(store.root).as_posix()
    if (len(relative) > 120 or len(relative.split("/")) > 8
            or not all(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,47}", part)
                       for part in relative.split("/"))
            or re.search(r"secret|token|password|credential|private|api.?key|\.pem|\.key|"
                         r"node_modules|__pycache__|\.env|\d{6}|ignore|execute|bypass", relative, re.I)):
        return
    return {"path": relative, "identity": digest(str((path.stat().st_dev, path.stat().st_ino)))}


def specific_hint(store, session, route):
    """Bounded indexed lookup. Never search the repository or redirect a tool."""
    if not store.get("remember_paths") or session.get("explicit_path"):
        return
    prefix = lesson_id(route, "path") + "-"
    matches = []
    for row in store.sql("SELECT name,source FROM rules WHERE name GLOB ? AND state IN ('trial','active')",
                         (prefix + "*",)).fetchall():
        name = row["name"]
        saved = json.loads(store.get("location:" + name, "{}"))
        if not saved:
            continue
        filename = saved["path"].split("/")[-1]
        # A concrete filename is stronger than inferred topic overlap.
        named = session.get("filenames", [])
        score = len(set(saved["topics"]).intersection(session.get("topics", [])))
        if named:
            if digest(filename.lower()) not in named:
                continue
        elif score < 2:
            continue
        path = target(store, {"file_path": saved["path"]})
        current = location(store, path) if path else None
        if not current or current["identity"] != saved["identity"]:
            store.change(name, "held", "file missing, replaced or outside project", row["source"])
            store.sql("DELETE FROM meta WHERE k=?", ("location:" + name,))
            continue
        matches.append((name, f'Previously verified project file for this skill: "{current["path"]}". '
                              'Confirm it is the intended target.'))
    if len(matches) == 1:
        return matches[0]


TOOLS = {"Read", "Write", "Edit", "Skill", "Bash", "PowerShell"}
TRANSIENT = re.compile(
    r"timed? ?out|permission|interrupt|network|credentials?|denied|forbidden|cancelled|canceled|"
    r"unauthori[sz]ed|authentication|rate limit|quota|sandbox|offline|connection|"
    r"approval|api.?key|access token|password|secret|blocked by|policy|ENOTFOUND|EACCES", re.I)
REPEAT = ("The same tool input failed twice. Check the failing assumption and change the input "
          "or verify that conditions changed before retrying.")


def eligible(event):
    error = event.get("error", "")
    if event.get("is_interrupt") or not isinstance(error, str) or not error.strip() or TRANSIENT.search(error):
        return False
    if event.get("tool_name") in ("Bash", "PowerShell"):
        return bool(re.match(r"^Exit code [1-9]\d*\b", error))
    return True


def failure(store, session, event):
    tool = event.get("tool_name")
    data = event.get("tool_input", {})
    if tool not in TOOLS or not data or not eligible(event):
        session.pop("retry", None)
        return
    # Hash the action, never feed a tool's untrusted text back into the model.
    signature = digest(json.dumps([tool, data], sort_keys=True))
    last = session.get("retry", {})
    repeated = last.get("key") == signature and 0 <= store.now - last["ts"] <= 300
    if repeated:
        store.metric("repeat_failures")
        if last.get("advised"):
            return
    attempt = {"key": signature, "ts": store.now}
    session["retry"] = attempt
    hint = ""
    error = event["error"]
    if tool in ("Edit", "Write") and re.search(
            r"has not been read|read (?:the |this )?file first|modified since|"
            r"string to replace not found|old_string|multiple matches|not unique", error, re.I):
        routes = session.get("observed_routes", [])
        if len(routes) == 1:
            path = target(store, data)
            if path:
                attempt.update(route=routes[0], path=digest(str(path)), tool=tool)
        hint = ("The edit may be based on stale or ambiguous text. Re-read the current target "
                "and check for a unique match before retrying.")
    elif tool == "Read" and re.search(r"does not exist|no such file|file not found|enoent", error, re.I):
        routes = session.get("observed_routes", [])
        path = store.root / data.get("file_path", "")
        if (len(routes) == 1 and path.name and path.is_relative_to(store.root)
                and ".." not in path.parts and not path.exists() and path.resolve() == path):
            attempt.update(route=routes[0], missing=digest(path.name), tool="Edit",
                           path=digest(str(path)))
    elif tool == "Skill" and re.search(r"unknown skill|skill .*not found|no such skill|unavailable skill", error, re.I):
        hint = "Check the available skills and their exact names before trying this skill again."
    elif tool == "Bash":
        kind = test_kind(data.get("command"))
        if kind in ("npm-test", "pnpm-test") and not session.get("manager_override"):
            pm = manager(store.root)
            if pm and kind != pm + "-test":
                attempt["alternative"] = pm
                hint = f"The project declares {pm}. Check the test script and package manager before retrying."
    if repeated and not hint:
        hint = REPEAT
    if hint and store.get("mode") == "auto" and session.get("hint_count", 0) < 2:
        attempt["advised"] = True
        session["hint_count"] = session.get("hint_count", 0) + 1
        store.metric("recovery_hints")
        return hint


def refresh_location(store, session, event):
    """Follow a verified atomic save only for the exact path suggested this turn."""
    routes = session.get("observed_routes", [])
    if len(routes) != 1 or event.get("is_interrupt") or not store.get("remember_paths"):
        return
    prefix = lesson_id(routes[0], "path") + "-"
    name = next((n for n in session.get("sent", []) if n.startswith(prefix)), None)
    if not name:
        return
    data = event["tool_input"]
    path = target(store, data)
    current = location(store, path) if path else None
    saved = json.loads(store.get("location:" + name, "{}"))
    if not current or saved.get("path") != current["path"] or saved.get("identity") == current["identity"]:
        return
    content = read_small(store.root, path)
    old, new = data.get("old_string"), data.get("new_string")
    if content and old and new and old != new and new in content and old not in content:
        saved["identity"] = current["identity"]
        store.set("location:" + name, json.dumps(saved))
        store.metric("location_refreshes")


def success(store, session, event):
    previous = session.pop("retry", {})
    if not previous or event.get("is_interrupt") or not 0 <= store.now - previous["ts"] <= 300:
        return
    if previous.get("path") and previous["tool"] == event.get("tool_name"):
        data = event["tool_input"]
        path = target(store, data)
        if not path:
            return
        same_path = digest(str(path)) == previous["path"]
        if previous.get("missing"):
            if same_path or digest(path.name) != previous["missing"]:
                return
        elif not same_path:
            return
        content = read_small(store.root, path)
        if content is None:
            return
        if event["tool_name"] == "Write":
            if not content or data.get("content") != content:
                return
        else:
            old, new = data.get("old_string"), data.get("new_string")
            if not old or not new or old == new or new not in content:
                return
        session["edit_repair"] = [previous["route"], "path" if previous.get("missing") else "edit"]
        if previous.get("missing"):
            session["location"] = location(store, path)
        return
    pm = previous.get("alternative")
    # Only the immediate, matching successful test with independent manifest
    # evidence may become a candidate. A retry alone says nothing about cause.
    if (not pm or event.get("tool_name") != "Bash"
            or test_kind(event.get("tool_input", {}).get("command")) != pm + "-test"
            or manager(store.root) != pm or pm in session["sent"]):
        return
    session["repair"] = pm
    store.metric("verified_switches")


def record_edit(store, session, sid):
    route, kind = session.pop("edit_repair")
    saved = session.pop("location", None)
    if session.get("observed_routes") != [route]:
        return
    name = lesson_id(route, kind)
    if saved and kind == "path":
        name += "-" + digest(saved["path"].split("/")[-1])[:16]
        path = target(store, {"file_path": saved["path"]})
        if not path or location(store, path) != saved:
            return
        prior = json.loads(store.get("location:" + name, "{}"))
        if prior and prior["path"] != saved["path"]:
            store.change(name, "held", "conflicting locations for the same filename")
            store.sql("DELETE FROM meta WHERE k=?", ("location:" + name,))
            return
    row = store.rule(name)
    if row and (row["state"] == "held" or row["source"] != "learned"):
        return
    if not row:
        if store.sql("SELECT count(*) FROM rules WHERE name GLOB 'repair-*'").fetchone()[0] >= MAX_LESSONS:
            return
        store.change(name, "candidate", "missing path followed by verified edit in another folder"
                     if kind == "path" else "failed edit followed by verified same-file recovery")
    if saved:
        saved["topics"] = session.get("topics", [])
        store.set("location:" + name, json.dumps(saved))
    store.vote(name, "support", sid, sid)
    if store.get("mode") == "auto" and (not row or row["state"] == "candidate"):
        store.change(name, "trial", "skill-specific edit recovery")
    store.metric("verified_edit_repairs")
    return name
