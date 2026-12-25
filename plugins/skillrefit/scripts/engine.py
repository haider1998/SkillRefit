"""Event processing. No network calls, model calls or command execution."""
import re

from signals import FACTS, UI, PM, SKILL, classify, manager, test_kind, ui_result
from store import digest, locate

LIVE = {"trial", "active"}


def config(store, model, name):
    versions = [(r[0], store.get("version:" + r[0], "?")) for r in store.sql(
        "SELECT skill FROM links WHERE name=? ORDER BY skill", (name,))]
    return digest(str((model, versions)))


def link(store, name, skill):
    if skill and store.sql("SELECT count(*) FROM links WHERE name=?", (name,)).fetchone()[0] < 32:
        store.sql("INSERT OR IGNORE INTO links VALUES(?,?)", (name, skill))


def learn(store, session, sid, name, artifact):
    row = store.rule(name)
    if row and row["state"] != "candidate":
        return
    if not row:
        store.change(name, "candidate", "observed correction")
    for skill in session.get("skills", []):
        link(store, name, skill)
    if store.vote(name, "support", sid, artifact) >= 2 and store.get("mode") == "auto":
        store.change(name, "trial", "two corroborated sessions")


def finish(store, session, sid):
    for name, artifact in session.pop("verified", {}).items():
        if name in session.get("wants", []):
            learn(store, session, sid, name, artifact)
        elif name in session.get("sent", []):
            row = store.rule(name)
            if row and row["state"] == "active" and row["source"] == "learned":
                store.sql("UPDATE rules SET uses=0 WHERE name=?", (name,))
            if row and row["state"] == "trial":
                if store.vote(name, "pass", sid, artifact) >= 2:
                    store.change(name, "active", "two matching follow-up checks")
    session.pop("turn", None)
    session.pop("sent", None)
    session.pop("wants", None)
    session.pop("skills", None)


def prompt(store, session, sid, event):
    text = event.get("prompt", "")
    token = digest(text)
    if session.get("turn") == token:
        return
    eligible, wants, cmd = classify(text)
    # A short follow-up can refer back to the immediately preceding admin task.
    if session.get("admin") and re.fullmatch(
            r"(please )?(use (the )?(compact )?datagrid|make (it|this) (more )?compact)[.!]?", text.strip(), re.I):
        eligible, wants, cmd = classify(text + " for the admin table")
    session["admin"] = bool(eligible & UI)
    session.update(turn=token, skills=[], sent=[], wants=sorted(wants), verified={})
    if cmd:
        session["skills"].append(digest(cmd.split(":")[0]))
    if store.get("mode") == "observe" and not wants:
        return
    if not eligible and not wants:
        return
    pm = manager(store.root) if (eligible | wants) & PM else ""
    if pm and pm in wants:
        # An explicit manifest is independent project evidence for this fact.
        session["verified"][pm] = sid
    if store.get("mode") == "observe":
        return
    facts = []
    for name in sorted(eligible - wants):
        row = store.rule(name)
        if not row or row["state"] not in LIVE:
            continue
        if name in PM and pm != name:
            if pm:
                store.change(name, "held", "package manager changed", row["source"])
            continue
        if name in UI and row["source"] == "learned" and not store.get("example"):
            continue
        model = session.get("model", "")
        if model:
            check = store.sql("SELECT verdict FROM checks WHERE name=? AND config=?",
                              (name, config(store, model, name))).fetchone()
            if check and check[0] in ("redundant", "harmful"):
                continue
        if row["state"] == "trial" and row["uses"] >= 5:
            store.change(name, "held", "trial missing verification")
            continue
        if row["source"] == "learned" and row["uses"] >= 30:
            store.change(name, "held", "needs revalidation")
            continue
        facts.append(FACTS[name])
        session["sent"].append(name)
        for skill in session["skills"]:
            link(store, name, skill)
        store.sql("UPDATE rules SET uses=uses+1 WHERE name=?", (name,))
    if facts:
        return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                      "additionalContext": " ".join(facts)}}


def tool(store, session, sid, event):
    tool_name = event.get("tool_name")
    data = event.get("tool_input", {})
    failed = event["hook_event_name"] == "PostToolUseFailure"
    if event.get("is_interrupt") or not session.get("turn"):
        return
    if tool_name == "Skill" and not failed:
        skill = data.get("skill", "")
        if SKILL.fullmatch(skill) and not skill.startswith("skillrefit:"):
            ref = digest(skill.split(":")[0])
            if ref not in session["skills"] and len(session["skills"]) < 12:
                session["skills"].append(ref)
                for name in session["sent"]:
                    link(store, name, ref)
    elif tool_name in ("Edit", "Write") and not failed and store.get("example"):
        names = (set(session["wants"]) | set(session["sent"])) & UI
        if not names:
            return
        path = data.get("file_path", "")
        target = store.root / path
        if not target.is_relative_to(store.root) or ".." in target.parts or target.resolve() != target:
            return
        registration = locate(target.parent)
        if not registration or registration[0] != store.root:
            return
        result = ui_result(store.root, path)
        artifact = digest(str((store.root / path).resolve()))
        if artifact == store.get("example_path"):
            return
        for name in names:
            session["verified"].pop(name, None)
            if result and digest(result[0]) == store.get("example") and (name == "grid" or result[1]):
                session["verified"][name] = artifact
    elif tool_name == "Bash":
        kind = test_kind(data.get("command"))
        if not kind:
            return
        if failed:
            err = event.get("error", "")
            if re.match(r"^Exit code [1-9]\d*\b", err) and not re.search(
                    r"timeout|timed out|permission|interrupt|network|credential|not found", err, re.I):
                session["failed"] = kind
        else:
            if session.get("failed") == kind:
                session.pop("failed")
                store.sql("INSERT OR IGNORE INTO recovery VALUES(?,?,?)", (kind, sid, store.now))
            pm = kind.split("-")[0]
            if pm in PM and pm in session["sent"] and manager(store.root) == pm:
                session["verified"][pm] = sid


def process(store, event):
    if store.get("paused") or not store.get("mode") or event.get("agent_id"):
        return
    if event.get("is_meta") or event.get("origin") in ("scheduled", "agent", "task", "system"):
        # Never attach the next tool call to a stale prompt.
        store.sql("DELETE FROM sessions WHERE id=?", (digest(event["session_id"]),))
        return
    if store.now - int(store.get("cleaned", "0")) >= 86400:
        store.prune()
    sid = digest(event["session_id"])
    session = store.session(sid)
    kind = event["hook_event_name"]
    tool_id = event.get("tool_use_id")
    if tool_id:
        unique = digest(sid + kind + tool_id)
        if not store.sql("INSERT OR IGNORE INTO seen VALUES(?,?)", (unique, store.now)).rowcount:
            return
    output = None
    if kind in ("SessionStart", "PostModelSwitch"):
        model = event.get("model") or event.get("new_model")
        session = {"model": digest(model) if model else ""}
    elif kind == "UserPromptSubmit":
        output = prompt(store, session, sid, event)
    elif kind in ("PostToolUse", "PostToolUseFailure"):
        tool(store, session, sid, event)
    elif kind == "Stop" and session.get("turn"):
        if store.get("brief_check") and ("brief" in session["wants"] or "brief" in session["sent"]):
            reply = event.get("last_assistant_message")
            if isinstance(reply, str) and 0 < len(reply.strip()) <= 400 and len(reply.splitlines()) <= 3:
                session["verified"]["brief"] = sid
        finish(store, session, sid)
    else:
        return
    store.save(sid, session)
    return output
