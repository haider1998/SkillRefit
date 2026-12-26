"""Bounded failure feedback and verified skill-specific recovery. No commands, paths or error strings are persisted."""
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
    if session.get("observed_routes") != [route]:
        return
    name = lesson_id(route, kind)
    row = store.rule(name)
    if row and (row["state"] == "held" or row["source"] != "learned"):
        return
    if not row:
        if store.sql("SELECT count(*) FROM rules WHERE name GLOB 'repair-*'").fetchone()[0] >= MAX_LESSONS:
            return
        store.change(name, "candidate", "missing path followed by verified edit in another folder"
                     if kind == "path" else "failed edit followed by verified same-file recovery")
    store.vote(name, "support", sid, sid)
    if store.get("mode") == "auto" and (not row or row["state"] == "candidate"):
        store.change(name, "trial", "skill-specific edit recovery")
    store.metric("verified_edit_repairs")
    return name
