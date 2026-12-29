"""Event processing. No network calls, model calls or command execution."""
import re

from intent import durable, typed_text
from signals import FACTS, UI, PM, classify, manager, test_kind, ui_result
from store import digest, locate

LIVE = {"trial", "active"}
SKILL_EVENT = re.compile(r"[a-zA-Z0-9_-]{1,64}(?::[a-zA-Z0-9_-]{1,64})?")


def config(store, model, name):
    versions = [(r[0], store.get("version:" + r[0], "?")) for r in store.sql(
        "SELECT skill FROM links WHERE name=? ORDER BY skill", (name,))]
    return digest(str((model, versions)))


def link(store, name, skill):
    if skill and store.sql("SELECT count(*) FROM links WHERE name=?", (name,)).fetchone()[0] < 32:
        store.sql("INSERT OR IGNORE INTO links VALUES(?,?)", (name, skill))


def learn(store, session, sid, name, artifact):
    row = store.rule(name)
    if row and row["state"] == "trial" and row["source"] == "learned":
        store.vote(name, "support", sid, artifact)
        return
    if row and row["state"] != "candidate":
        return
    repair = session.get("repair") == name
    if not row:
        store.change(name, "candidate", "verified test runner switch" if repair else "observed correction")
    for skill in session.get("skills", []):
        link(store, name, skill)
    support = store.vote(name, "support", sid, artifact)
    if store.get("mode") != "auto":
        return
    if support >= 2:
        store.change(name, "trial", "two corroborated sessions")
    elif repair:
        store.change(name, "trial", "successful test switch matches project manifest")
    elif session.get("corrected") and name.startswith("pattern-"):
        store.change(name, "trial", "verified follow-up correction")
        store.metric("correction_trials")
    elif session.get("durable"):
        store.change(name, "trial", "explicit ongoing preference with matching result")
        store.metric("explicit_trials")
    elif name.startswith("pattern-"):
        session["local"] = list(dict.fromkeys(session.get("local", []) + [name]))[-8:]


def finish(store, session, sid):
    if session.get("edit_repair"):
        from recovery import record_edit
        name = record_edit(store, session, sid)
        if name:
            for skill in session["skills"]:
                link(store, name, skill)
    repair = session.get("repair")
    if repair and repair == manager(store.root):
        session["wants"].append(repair)
        session["verified"][repair] = sid
    for name, artifact in session.pop("verified", {}).items():
        if name in session.get("wants", []):
            learn(store, session, sid, name, artifact)
        elif name in session.get("sent", []):
            row = store.rule(name)
            if row and row["state"] == "active" and row["source"] == "learned":
                store.sql("UPDATE rules SET uses=0 WHERE name=?", (name,))
            if row and row["state"] == "trial" and not store.sql(
                    "SELECT 1 FROM evidence WHERE name=? AND kind='support' AND session=?",
                    (name, sid)).fetchone():
                if store.vote(name, "pass", sid, artifact) >= 2:
                    store.change(name, "active", "two matching follow-up checks")
    session.pop("turn", None)
    session.pop("sent", None)
    session.pop("wants", None)
    session.pop("skills", None)
    session.pop("durable", None)
    session.pop("corrected", None)
    session.pop("failed", None)
    session.pop("retry", None)
    session.pop("repair", None)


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
    session.update(turn=token, skills=[], observed_routes=[], sent=[], wants=sorted(wants), verified={},
                   durable=durable(text), hint_count=0,
                   skip_repair=bool(re.search(r"\b(?:do not|don.t|never|no|skip|without|this time|one.off|avoid)\b", text, re.I)),
                   manager_override=bool(re.search(r"\b(?:npm|pnpm|yarn|bun|one.off|this time|without|skip|avoid)\b", text, re.I)))
    session.pop("failed", None)
    session.pop("retry", None)
    session.pop("repair", None)
    session.pop("edit_repair", None)
    session.pop("location", None)
    if store.get("remember_paths"):
        session["explicit_path"] = "/" in text.lstrip("/") or "\\" in text
        session["filenames"] = [digest(x.lower()) for x in re.findall(
            r"\b[\w-]+(?:\.[\w-]+)+\b", text[:900])[:8]]
    session.pop("pattern_sent", None)
    session.pop("draft", None)
    if cmd:
        session["skills"].append(digest(cmd.split(":")[0]))
    if not eligible and not wants and not store.get("adaptive"):
        return
    pm = manager(store.root) if (eligible | wants) & PM else ""
    if pm and pm in wants:
        # An explicit manifest is independent project evidence for this fact.
        session["verified"][pm] = sid
    facts = []
    if store.get("profile") and store.get("adaptive") and store.get("mode") == "auto":
        import workflows
        workflows.prepare(store, session, text, facts)
    if store.get("adaptive"):
        import adaptive
        if adaptive.prepare(session, text):
            recall(store, session, facts, digest(cmd) if cmd else None)
    if store.get("mode") == "observe":
        return
    for name in sorted(eligible - wants):
        if name == "brief" and session.get("pattern_sent"):
            continue
        if len(" ".join(facts + [FACTS[name]])) <= 300:
            deliver(store, session, name, FACTS[name], facts, pm)
    return context(store, event, facts)


def context(store, event, facts):
    if facts:
        content = " ".join(facts)
        store.metric("reminders")
        store.metric("context_bytes", len(content.encode()))
        return {"hookSpecificOutput": {"hookEventName": event["hook_event_name"],
                                      "additionalContext": content}}


def recall(store, session, facts, route):
    if store.get("mode") == "observe" or not store.get("adaptive"):
        return
    import adaptive
    if route and session.get("workflow"):
        import workflows
        workflows.recall(store, session, facts, route)
    pair = adaptive.match(store, session, route)
    if pair and pair[1] and deliver(store, session, pair[0], pair[1], facts, scoped=pair[2]):
        session["pattern_sent"] = pair[0]
        store.metric("adaptive_reminders")


def recall_repair(store, session, facts, route, sid):
    if not store.get("adaptive") or store.get("mode") == "observe" or session.get("skip_repair"):
        return
    from recovery import lesson_id, lesson_text, specific_hint
    specific = specific_hint(store, session, route)
    if specific:
        if try_repair(store, session, facts, *specific, sid):
            store.metric("location_reminders")
        return
    for kind in ("path", "edit"):
        name = lesson_id(route, kind)
        if try_repair(store, session, facts, name, lesson_text(name), sid):
            return


def try_repair(store, session, facts, name, advice, sid):
    row = store.rule(name)
    if not row or row["state"] not in LIVE or name in session["sent"]:
        return
    if row["source"] == "learned":
        if store.sql("SELECT 1 FROM evidence WHERE name=? AND session=?", (name, sid)).fetchone():
            return
        if row["uses"] >= 2 or not store.count(name, "support"):
            store.change(name, "held", "short recovery trial ended")
            return
    if len(" ".join(facts + [advice])) <= 300 and deliver(store, session, name, advice, facts):
        store.vote(name, "shown", sid, sid)
        store.metric("skill_repair_reminders")
        return True


def deliver(store, session, name, fact, facts, pm="", scoped=False):
    row = store.rule(name)
    local = (row and row["state"] == "candidate" and store.get("mode") == "auto"
             and name in session.get("local", []))
    if not row or (row["state"] not in LIVE and not local and not scoped):
        return False
    if name in PM and pm != name:
        if pm:
            store.change(name, "held", "package manager changed", row["source"])
        return False
    if name in UI and row["source"] == "learned" and not store.get("example"):
        return False
    model = session.get("model", "")
    if model:
        check = store.sql("SELECT verdict FROM checks WHERE name=? AND config=?",
                          (name, config(store, model, name))).fetchone()
        if check and check[0] in ("redundant", "harmful"):
            return False
    if row["state"] == "trial" and row["uses"] >= 5:
        store.change(name, "held", "trial missing verification")
        return False
    if row["source"] == "learned" and row["uses"] >= 30:
        store.change(name, "held", "needs revalidation")
        return False
    facts.append(fact)
    if local:
        session["local"].remove(name)
        store.metric("session_reminders")
    elif scoped:
        store.metric("skill_previews")
    session["sent"].append(name)
    for skill in session["skills"]:
        link(store, name, skill)
    store.sql("UPDATE rules SET uses=uses+1 WHERE name=?", (name,))
    return True


def register_skill(store, session, skill):
    if SKILL_EVENT.fullmatch(skill) and not skill.startswith("skillrefit:"):
        route = digest(skill.lower())
        observed = session.setdefault("observed_routes", [])
        if route not in observed and len(observed) < 2:
            observed.append(route)
        ref = digest(skill.split(":")[0].lower())
        if ref not in session["skills"] and len(session["skills"]) < 12:
            session["skills"].append(ref)
            for name in session["sent"]:
                link(store, name, ref)


def tool(store, session, sid, event):
    tool_name = event.get("tool_name")
    data = event.get("tool_input", {})
    failed = event["hook_event_name"] == "PostToolUseFailure"
    if event.get("is_interrupt") or not session.get("turn"):
        return
    if tool_name == "Skill" and not failed:
        skill = data.get("skill", "")
        register_skill(store, session, skill)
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
            from recovery import eligible
            session.pop("failed", None)
            if eligible(event) and not re.search("not found", err, re.I):
                session["failed"] = kind
        else:
            if session.get("failed") == kind:
                session.pop("failed")
                store.sql("INSERT OR IGNORE INTO recovery VALUES(?,?,?)", (kind, sid, store.now))
            pm = kind.split("-")[0]
            if pm in PM and pm in session["sent"] and manager(store.root) == pm:
                session["verified"][pm] = sid


def process(store, event):
    if store.get("paused") or not store.get("mode"):
        return
    actor = event.get("agent_id")
    if actor and event["hook_event_name"] != "PostToolUseFailure":
        return
    sid = digest(event["session_id"])
    if actor:
        sid = digest("agent:" + sid + ":" + actor)
    if (event.get("is_meta") or event.get("origin") in ("scheduled", "agent", "task", "system")
            or event["hook_event_name"] == "UserPromptSubmit" and typed_text(event) is None):
        # Never attach the next tool call to a stale prompt.
        store.sql("DELETE FROM sessions WHERE id=?", (sid,))
        return
    if store.now - int(store.get("cleaned", "0")) >= 86400:
        store.prune()
    session = store.session(sid)
    kind = event["hook_event_name"]
    tool_id = event.get("tool_use_id")
    if tool_id:
        unique = digest(sid + kind + tool_id)
        if not store.sql("INSERT OR IGNORE INTO seen VALUES(?,?)", (unique, store.now)).rowcount:
            return
    output = None
    store.metric("events")
    if kind in ("SessionStart", "PostModelSwitch"):
        model = event.get("to_model") or event.get("model") or event.get("new_model")
        session = {"model": digest(model) if model else "", "native": session.get("native", [])}
        if kind == "SessionStart" and store.get("native_index"):
            import adaptive
            session["native"] = adaptive.native_matches(store)
    elif kind == "UserPromptSubmit":
        output = prompt(store, session, sid, event)
    elif kind in ("PreToolUse", "UserPromptExpansion") and session.get("turn"):
        skill = (event.get("command_name", "") if kind == "UserPromptExpansion"
                 else event.get("tool_input", {}).get("skill", ""))
        if SKILL_EVENT.fullmatch(skill) and not skill.startswith("skillrefit:"):
            facts = []
            recall(store, session, facts, digest(skill.lower()))
            recall_repair(store, session, facts, digest(skill.lower()), sid)
            output = context(store, event, facts)
            if kind == "UserPromptExpansion":
                register_skill(store, session, skill)
    elif kind in ("PostToolUse", "PostToolUseFailure"):
        duration = event.get("duration_ms")
        if type(duration) is int and 0 <= duration <= 86400000:
            store.metric("timed_tools")
            store.metric("tool_ms", duration)
        store.metric("tool_ok" if kind == "PostToolUse" else "tool_failed")
        if (actor or session.get("turn")) and store.get("adaptive") and not session.get("skip_repair"):
            if kind == "PostToolUseFailure":
                from recovery import failure
                session.pop("repair", None)
                session.pop("edit_repair", None)
                session.pop("location", None)
                hint = failure(store, session, event)
                if hint:
                    output = context(store, event, [hint])
            elif session.get("retry"):
                from recovery import success
                success(store, session, event)
        if kind == "PostToolUse" and store.get("adaptive") and event.get("tool_name") in ("Edit", "Write"):
            if event["tool_name"] == "Edit" and session.get("sent"):
                from recovery import refresh_location
                refresh_location(store, session, event)
            import adaptive
            adaptive.observe_edit(store, session, event)
        if kind == "PostToolUse" and store.get("adaptive") and event.get("tool_name") == "AskUserQuestion":
            import adaptive
            adaptive.observe_choice(session, event)
        if "workflow" in session and session.get("turn"):
            import workflows
            workflows.observe(store, session, event)
        tool(store, session, sid, event)
        if (kind == "PostToolUse" and event.get("tool_name") == "Skill" and session.get("turn")
                and not event.get("is_interrupt") and session.get("observed_routes")):
            facts = []
            route = digest(event["tool_input"]["skill"].lower())
            recall(store, session, facts, route)
            recall_repair(store, session, facts, route, sid)
            output = context(store, event, facts)
    elif kind == "StopFailure":
        store.metric("failed_turns")
        session = {"model": session.get("model", ""), "native": session.get("native", [])}
    elif kind == "Stop" and session.get("turn"):
        if event.get("stop_hook_active"):
            store.save(sid, {"model": session.get("model", ""), "native": session.get("native", [])})
            return
        if store.get("brief_check") and ("brief" in session["wants"] or "brief" in session["sent"]):
            reply = event.get("last_assistant_message")
            if isinstance(reply, str) and 0 < len(reply.strip()) <= 400 and len(reply.splitlines()) <= 3:
                session["verified"]["brief"] = sid
        if store.get("adaptive"):
            import adaptive
            adaptive.record(store, session, sid, event.get("last_assistant_message"))
        if "workflow" in session:
            import workflows
            workflows.finish(store, session, sid, event.get("last_assistant_message"))
        finish(store, session, sid)
    else:
        return
    store.save(sid, session)
    return output
