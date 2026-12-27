"""Opt-in, machine-local workflow profiles. Never replay tool input or output."""
import json
import re

import preferences
import tool_learning
from store import data_dir, digest

EXCEPTION = re.compile(
    r"\b(?:no|not|never|skip|avoid|without|instead|only|ignore|override|except|temporary|"
    r"this (?:time|once|run|session|task|project)|just|for now|direct(?:ly)?|code first|one.off|"
    r"do differently|bypass|don.t|can.t|disable|forget)\b", re.I)
EXTERNAL = re.compile(r"\b(?:external|third.party|public|outbound) (?:https? |rest )?(?:apis?|services?|endpoints?|requests?)\b", re.I)
CURL = re.compile(r'curl (-[fsSL]+) (?:(--proxy|-x) "\$(?:HTTPS|CORP|COMPANY)_PROXY" )?(https://[a-zA-Z0-9.-]+(?:/[a-zA-Z0-9._/-]*)?)')
PROXY = ("A previous external request succeeded after a proxy retry. Check whether the approved "
         "proxy applies here before connecting. Follow current network policy.")
NOTE = re.compile(r"For this skill, (?:remember: |always )([A-Za-z][A-Za-z ,.'-]{5,139})", re.I)


def attach(s):
    if getattr(s, "workflow_attached", False):
        return
    path = data_dir() / ("workflow-" + digest(s.get("profile")) + ".sqlite3")
    if path.is_symlink():
        raise ValueError("Refusing linked profile")
    s.sql("ATTACH DATABASE ? AS wf", (str(path),))
    s.sql("""CREATE TABLE IF NOT EXISTS wf.lessons(
          id TEXT PRIMARY KEY, route TEXT, kind TEXT, value TEXT, active INTEGER, ts INTEGER)""")
    s.workflow_attached = True


def manage(s, action, value):
    if action in ("join", "approve", "forget", "share", "restrict") and not value:
        raise ValueError("Specify a profile name or lesson ID")
    if action == "join":
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}", value) or not s.get("adaptive") or s.get("mode") != "auto":
            raise ValueError("Enable --adaptive in auto mode and use a short alphanumeric profile name")
        s.set("profile", value)
        s.sql("DELETE FROM sessions")
    if action == "leave":
        s.set("profile", "")
        s.sql("DELETE FROM sessions")
    if not s.get("profile"):
        if action in ("approve", "forget", "share", "restrict"):
            raise ValueError("No profile selected")
        return {"profile": None, "lessons": []}
    attach(s)
    prefix = "pending:" + digest(s.get("profile")) + ":"
    if action in ("share", "restrict"):
        row = s.sql("SELECT value FROM wf.lessons WHERE id=? AND kind='preference'", (value,)).fetchone()
        if not row:
            raise ValueError("Only scoped preferences can be shared with other skills")
        payload = json.loads(row[0])
        if not payload["topics"] or payload["topics"] == ["ui"]:
            raise ValueError("Choose a preference with a specific task topic")
        payload["shared"] = action == "share"
        s.sql("UPDATE wf.lessons SET value=? WHERE id=?", (json.dumps(payload), value))
    if action in ("approve", "forget"):
        key = prefix + value
        if s.get(key):
            note = json.loads(s.get(key))
            if action == "approve" and not save(s, note["route"], "note", note["value"]):
                raise ValueError("Profile full. Forget a lesson before approving another.")
            s.sql("DELETE FROM meta WHERE k=?", (key,))
        elif action == "approve" or not s.sql("DELETE FROM wf.lessons WHERE id=?", (value,)).rowcount:
            raise ValueError("Unknown lesson or no pending note in this project")
    lessons = [dict(row) for row in s.sql("SELECT * FROM wf.lessons ORDER BY ts DESC,id")]
    for lesson in lessons:
        if lesson["kind"] == "preference":
            payload = json.loads(lesson["value"])
            lesson.update(value=payload["value"], shared=payload.get("shared", False),
                          evidence=payload["evidence"], topic_count=len(payload["topics"]))
        elif lesson["kind"] == "repair":
            lesson["value"] = tool_learning.render(lesson["value"])
    lessons.extend(json.loads(row[0]) for row in s.sql("SELECT v FROM meta WHERE k GLOB ?", (prefix + "*",)))
    return {"profile": s.get("profile"), "lessons": lessons}


def propose(s, route, value):
    # Keep readable text in its originating project until reviewed by the operator.
    uid = digest(route + ":note:" + value)
    attach(s)
    if s.sql("SELECT 1 FROM wf.lessons WHERE id=?", (uid,)).fetchone():
        return
    if s.sql("SELECT count(*) FROM meta WHERE k GLOB 'pending:*'").fetchone()[0] < 32:
        key = "pending:" + digest(s.get("profile")) + ":" + uid
        s.set(key, json.dumps(dict(id=uid, kind="note", route=route, value=value, active=0, ts=s.now)))


def save(s, route, kind, value, slot=""):
    attach(s)
    uid = digest(route + ":" + kind + (":" + value if kind == "note" else slot))
    if not s.sql("SELECT 1 FROM wf.lessons WHERE id=?", (uid,)).fetchone():
        if s.sql("SELECT count(*) FROM wf.lessons").fetchone()[0] >= 128:
            return False
    s.sql("""INSERT INTO wf.lessons VALUES(?,?,?,?,?,?)
          ON CONFLICT(id) DO UPDATE SET value=excluded.value,ts=excluded.ts""",
          (uid, route, kind, value, 1, s.now))
    return True


def prepare(s, session, text, facts):
    previous = session.pop("last_route", "")
    previous_topics = session.pop("last_topics", [])
    state = session["workflow"] = {}
    if text.startswith("/skillrefit:") or len(text) > 500 or re.search(r'[\n\r<>"`\[\]]|://', text) or EXCEPTION.search(text):
        return
    state["allow_retry"] = True
    state["current"] = preferences.topics(text)
    note = NOTE.fullmatch(text.strip())
    pref = preferences.extract(text, previous_topics)
    # Naming the skill itself is not an override of its design workflow.
    request = re.sub(r"\b(?:use|using) (?:the )?(?:[\w-]+:)?[\w-]+ skill\b", "", text, flags=re.I)
    if note and not re.search(r"\b(?:password|secret|credential|token|api key|private key)\b", text, re.I):
        state.update(kind="note", value=note[1], previous=previous)
    elif pref:
        state.update(pref, previous=previous)
    elif not re.search(r"\b(?:use|using|prefer|proxy|proxies|internal|localhost)\b", request, re.I):
        state["recall"] = True
        if EXTERNAL.search(text):
            attach(s)
            if s.sql("SELECT 1 FROM wf.lessons WHERE kind='proxy' AND active=1 AND ts>=?",
                     (s.now - 30 * 86400,)).fetchone():
                facts.append(PROXY)


def recall(s, session, facts, route):
    state = session.get("workflow", {})
    if not state.get("recall") or route in state.get("sent", []):
        return
    attach(s)
    candidates = []
    for row in s.sql("""SELECT * FROM wf.lessons WHERE active=1 AND (route=? OR kind='preference')
                        ORDER BY route=? DESC,ts DESC,id""", (route, route)):
        slot = row["id"]
        priority = 1
        if row["kind"] == "preference":
            payload = json.loads(row["value"])
            if row["route"] != route and not payload.get("shared"):
                continue
            priority = (2 if row["route"] != route else 0 if payload["topics"] else 1)
            slot = payload["slot"]
            hint = preferences.render(payload, state["current"])
            if not hint:
                continue
        elif row["kind"] == "repair":
            if s.now - row["ts"] > 30 * 86400:
                continue
            hint = tool_learning.render(row["value"])
            if not hint:
                continue
        elif row["kind"] == "note" and NOTE.fullmatch("For this skill, remember: " + row["value"]):
            hint = "Reviewed skill preference, subject to current instructions: " + row["value"]
        else:
            continue
        candidates.append((priority, slot, hint))
    seen = set()
    for _, slot, hint in sorted(candidates, key=lambda item: item[0]):
        if slot in seen:
            continue
        seen.add(slot)
        if len(" ".join(facts + [hint])) <= 300:
            facts.append(hint)
            state.setdefault("sent", []).append(route)


def observe(s, session, event):
    if event.get("tool_name", "").startswith("mcp__"):
        tool_learning.observe(s, session, event)
        return
    if event.get("tool_name") != "Bash":
        return
    state = session.get("workflow", {})
    if not state.get("allow_retry"):
        return
    pending = state.pop("retry", None)
    match = CURL.fullmatch(event.get("tool_input", {}).get("command", ""))
    if not match or "f" not in match[1] or event.get("is_interrupt"):
        return
    target = digest(match[1] + " " + match[3])
    if event["hook_event_name"] == "PostToolUseFailure":
        if not match[2] and re.match(r"^Exit code (6|7)\b", event.get("error", "")):
            state["retry"] = [target, s.now]
        state.pop("proxy", None)
    elif pending and match[2] and pending[0] == target and 0 <= s.now - pending[1] <= 300:
        response = event.get("tool_response")
        if (isinstance(response, dict) and not response.get("interrupted")
                and not response.get("is_error") and not response.get("error")
                and response.get("exitCode", 0) == 0 and response.get("exit_code", 0) == 0):
            state["proxy"] = True


def finish(s, session, sid, reply):
    state = session.pop("workflow", {})
    if state.get("proxy"):
        save(s, "", "proxy", "Check approved proxy for external requests")
    routes = session.get("observed_routes", [])
    route = routes[0] if len(routes) == 1 else ""
    if route and state.get("repair"):
        repair = state["repair"]
        save(s, route, "repair", json.dumps(repair), repair["tool"] + ":" + repair["field"])
    if route:
        session["last_route"] = route
        session["last_topics"] = state.get("current", [])
    target = route or state.get("previous")
    if not state.get("kind") or len(routes) > 1 or not target:
        return
    if state["kind"] == "note":
        propose(s, target, state["value"])
        return
    # A single ordinary request is weak evidence. Keep it in the source
    # project until a second session independently repeats the choice.
    if state["kind"] == "preference":
        key = "workflow-vote:" + digest(s.get("profile") + ":" + target + state["slot"])
        evidence = "ongoing request"
        if not state["explicit"] and state.get("correction") and isinstance(reply, str):
            phrase = state["value"].partition(" ")[2]
            if (len(phrase) >= 4 and len(reply) <= 8192 and not preferences.UNSAFE.search(reply.strip())
                    and re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", reply, re.I)):
                state["explicit"] = True
                evidence = "follow-up correction with matching reply"
        if not state["explicit"]:
            evidence = "two independent requests"
            vote = s.get(key).split(":")
            if (len(vote) != 3 or vote[0] != state["value"] or vote[1] == sid
                    or s.now - int(vote[2]) > 30 * 86400):
                s.sql("DELETE FROM meta WHERE k IN (SELECT k FROM meta WHERE k GLOB 'workflow-vote:*' "
                      "ORDER BY rowid DESC LIMIT -1 OFFSET 127)")
                s.set(key, f"{state['value']}:{sid}:{s.now}")
                return
        s.sql("DELETE FROM meta WHERE k=?", (key,))
    payload = json.dumps(dict(value=state["value"], topics=state["topics"],
                              slot=state["value"].split()[0] if state["value"].startswith(
                                  ("use ", "sort by ", "group by ", "format as ", "export as ")) else state["slot"],
                              evidence=evidence))
    save(s, target, "preference", payload, state["slot"])
