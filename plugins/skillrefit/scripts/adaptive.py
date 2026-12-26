"""Learn small, project-local conventions from shared words and verified results.

No transcript scan, generative pass, embeddings or execution of learned text.
Labels are data, never command strings. Only independent sessions vote.
"""
import json
import os
from pathlib import Path
import re
import stat

from intent import UNSAFE, canonical
from signals import read_small
from store import digest, locate

PREFIX = "pattern-"
LIMIT = 48
STOP = set("""the and for our this that when with from use please always only prefer instead
return make keep must write produce generate include show create give new add change update
switch replace into using about need want should every all your these just remember project future
give output response result format fields keys columns headings heading field column key labels
order ordered exactly named object json markdown table csv first last following then reply
read print called correct actually same next time below like than rather here containing
prefer convention each short fix file report my now code example examples detail one two
standard per again try apply final different summary describe send draft provide build data
want than where use typically give name plain text important across these change between
prepare item another more also today task based requested please specifically
going forward default now team latest should could would can usual summarize arrange organize
our their provide list section bullet under split please follow present structure layout""".split())
WORD = re.compile(r"[a-zA-Z][a-zA-Z0-9_]{1,30}")
BAD = re.compile(
    r"secret|passw|credential|private.?key|api.?key|access.?key|token|authorization|bearer|"
    r"system.?prompt|ignore|override|execute|bypass|sudo|upload|download|https?://|"
    r"\b(?:tool|tools|instructions?|shell|bash|commands?|run|delete|exec|eval|exfiltrate|"
    r"encrypt|permission|policy|prompt|writefile)\b", re.I)
EXCEPT = re.compile(
    r"\b(?:never|not|except|without|skip|avoid|temporary|temporarily|one.off|"
    r"just this|only this|for now|this time|today only|once|instead today|"
    r"prototype|sample|pretend|simulate|pasted|quoted?|example|explain|this session|this task|this run|for today|someone said|"
    r"tell me about|different format|alternative|freeform|prose|plain text)\b|n't\b", re.I)
SWAP = re.compile(r"\b(?:use|prefer|switch to)\s+([A-Za-z][A-Za-z0-9_]+)\s+"
                  r"(?:instead of|over|rather than)\s+([A-Za-z][A-Za-z0-9_]+)\b", re.I)
FORMAT = re.compile(r"\b(json|csv|markdown|keys?|headings?|fields?|columns?|format|labels?|schema|table)\b", re.I)
LIST = re.compile(r"\b[A-Za-z][\w ]{0,31},\s+(?:and\s+)?[A-Za-z]", re.I)
KIND = re.compile(r"\b(json|csv|headings|table)\b", re.I)
CHOICES = {"json": "JSON", "csv": "CSV", "markdown table": "table",
           "markdown headings": "headings"}
FORMAT_NAMES = {value: label if label.startswith("markdown") else value
                for label, value in CHOICES.items()}


def valid(label):
    return (isinstance(label, str) and 2 <= len(label) <= 32
            and not BAD.search(label) and not re.search(r"\d{4}|[A-Za-z0-9]{21}", label)
            and all(WORD.fullmatch(part) for part in label.split(" "))
            and len(label.split()) <= 3)


def features(text):
    # Store opaque topic IDs, not the source text. Normalize simple plurals only.
    words = []
    for word in WORD.findall(canonical(text.lower())):
        if word.endswith("s") and not word.endswith(("ss", "us", "is")) and len(word) > 4:
            word = word[:-1]
        if word not in STOP and len(word) > 2:
            words.append(digest(word))
    return list(dict.fromkeys(words))[:32]


def result_shape(reply):
    if not isinstance(reply, str) or not 0 < len(reply) <= 16384:
        return
    text = reply.strip()
    if text.startswith("```") and text.endswith("```"):
        text = text.partition("\n")[2][:-3].strip()
    if text.startswith("{"):
        try:
            labels = list(json.loads(text))
        except (ValueError, RecursionError):
            return
        kind = "JSON"
    elif re.search(r"(?m)^#{1,4} ", text):
        labels = re.findall(r"(?m)^#{1,4} +([^\n]+?) *$", text)
        kind = "headings"
    elif text.startswith("|") and re.search(r"(?m)^\|\s*:?-{2,}", text):
        labels = [x.strip() for x in text.splitlines()[0].strip("|").split("|")]
        kind = "table"
    elif "\n" in text and "," in text.splitlines()[0]:
        labels = [x.strip() for x in text.splitlines()[0].split(",")]
        if any(line.count(",") != len(labels) - 1 for line in text.splitlines()[1:]):
            return
        kind = "CSV"
    else:
        return
    if (2 <= len(labels) <= 6 and len(set(labels)) == len(labels)
            and all(map(valid, labels)) and sum(map(len, labels)) <= 88):
        return kind, labels


def render(rule):
    labels = rule["labels"]
    if rule["kind"] == "choice":
        label = FORMAT_NAMES.get(labels[0])
        return f"Preferred format for this task: {label}. Follow any explicit override." if label else ""
    if not all(map(valid, labels)):
        return ""
    if rule["kind"] == "symbol":
        return f'Project code convention: prefer identifier "{labels[0]}" over "{labels[1]}".'
    return f'Project output convention ({rule["kind"]}, in order): ' + json.dumps(labels) + "."


def observe_choice(session, event):
    """Accept one exact, offered output format. Never infer consent or keep free text."""
    draft = session.get("draft")
    if not draft or draft["explicit"] or session.get("pattern_sent") or draft.get("covered"):
        return
    if "choice" in draft:
        draft["choice"] = None
        return
    draft["choice"] = None
    data = event.get("tool_input", {})
    result = event.get("tool_response")
    if not isinstance(result, dict) or not isinstance(data, dict) or event.get("is_interrupt"):
        return
    questions = data.get("questions")
    answers = result.get("answers")
    if (not isinstance(questions, list) or len(questions) != 1 or not isinstance(questions[0], dict)
            or not isinstance(answers, dict) or len(answers) != 1 or result.get("response")
            or (data.get("answers") and data["answers"] != answers)):
        return
    item = questions[0]
    question = item.get("question")
    if (not isinstance(question, str) or item.get("multiSelect") or len(question) > 180
            or not re.search(r"\b(?:format|layout)\b", question, re.I)
            or re.search(r"\b(?:input|source|temporary|once|this time|only|today|sample)\b", question, re.I)
            or BAD.search(question)):
        return
    options = item.get("options")
    answer = answers.get(question)
    if not isinstance(options, list) or not 2 <= len(options) <= 4 or not isinstance(answer, str):
        return
    labels = [option.get("label") for option in options if isinstance(option, dict)]
    if len(labels) != len(options) or labels.count(answer) != 1:
        return
    draft["choice"] = CHOICES.get(answer.lower())


def definitions(s):
    return {r[0][6:]: json.loads(r[1]) for r in s.sql(
        "SELECT k,v FROM meta WHERE k GLOB 'shape:pattern-*' LIMIT ?", (LIMIT,))}


def scopes(rule):
    return [rule["topics"], *rule.get("aliases", [])]


def overlap(words, rule):
    return max(len(words.intersection(scope)) for scope in scopes(rule))


def native_matches(s):
    """Recognize explicit inline facts only. Never follow topic links."""
    index = s.get("native_index")
    if not index or os.getenv("CLAUDE_CODE_DISABLE_AUTO_MEMORY", "").lower() in ("1", "true"):
        return []
    path = Path(index)
    try:
        if path.name != "MEMORY.md" or path.resolve() != path or not path.is_file():
            return []
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) |
                     getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))
        with os.fdopen(fd, "rb") as f:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                return []
            lines = f.read(25000).decode("utf-8", "ignore").splitlines()[:200]
    except (OSError, RuntimeError):
        return []
    matched = set()
    kinds = {"JSON": "json", "headings": "headings", "CSV": "csv", "table": "table"}
    rules = definitions(s)
    for line in lines:
        if len(line) > 300 or "[" in line or EXCEPT.search(line) or BAD.search(line):
            continue
        words = set(features(line))
        for name, rule in rules.items():
            cue = kinds.get(rule["kind"])
            if not cue or not re.search(r"\b" + cue + r"\b", line, re.I):
                continue
            labels = r"\s*,\s*".join(map(re.escape, rule["labels"]))
            if overlap(words, rule) >= 2 and re.search(r"\b" + labels + r"\b[. ]*$", line):
                matched.add(name)
    return sorted(matched)


def prepare(session, text):
    previous = session.pop("topics", [])
    session.pop("draft", None)
    if (not text or len(text) > 900 or any(x in text for x in ("\n", "<", ">", "[", "]", "```", "@", '"'))
            or BAD.search(text) or EXCEPT.search(text) or text.startswith("/skillrefit:")):
        return
    body = re.sub(r"^/[\w:-]+\s+", "", text)
    topics = features(body)
    swap = SWAP.search(body)
    draft = {"topics": topics, "terms": [digest(w.lower()) for w in WORD.findall(body)][:100]}
    if swap and all(map(valid, swap.groups())) and swap[1] != swap[2]:
        draft["swap"] = list(swap.groups())
    draft["explicit"] = bool(FORMAT.search(body) or swap or LIST.search(body))
    draft["kinds"] = list(set(KIND.findall(body.lower())))
    if draft["explicit"] and re.match(r"^(?:no|instead|actually|redo|please redo)[, ]+", body, re.I):
        # Only a clear follow-up with a usable preceding scope can start a quick trial.
        if len(previous) >= 2 and not UNSAFE.search(body):
            draft["correction"] = True
        draft["topics"] = list(dict.fromkeys(previous + topics))[:32]
    session["topics"] = draft["topics"]
    session["draft"] = draft
    return draft


def match(s, session, plugin=None):
    draft = session.get("draft")
    if not draft or draft["explicit"] or session.get("pattern_sent") or draft.get("covered"):
        return
    ranked = []
    for name, rule in definitions(s).items():
        row = s.rule(name)
        if not row or row["state"] == "held":
            continue
        # An explicitly requested label or symbol takes priority over recall.
        if any(digest(w.lower()) in draft["terms"] for x in rule["labels"] for w in x.split()):
            continue
        score = overlap(set(draft["topics"]), rule)
        same_plugin = plugin and plugin in rule["plugins"]
        scoped = bool(row["state"] == "candidate" and s.get("mode") == "auto"
                      and score >= 2 and same_plugin and len(rule["plugins"]) == 1
                      and row["uses"] < 2)
        if row["state"] == "candidate" and not scoped and name not in session.get("local", []):
            continue
        if score >= 2 or (same_plugin and score >= 1):
            ranked.append((score, name, rule, scoped))
    ranked.sort(reverse=True)
    if not ranked or len(ranked) > 1 and ranked[0][0] == ranked[1][0]:
        return
    _, name, rule, scoped = ranked[0]
    if name in session.get("native", []):
        draft["covered"] = True
        s.metric("native_matches")
        return
    return name, render(rule), scoped


def observe_edit(s, session, event):
    draft = session.get("draft", {})
    swap = draft.get("swap")
    sent = session.get("pattern_sent")
    if not swap and sent:
        rule = definitions(s).get(sent, {})
        if rule.get("kind") == "symbol":
            swap = rule["labels"]
    if not swap:
        return
    data = event.get("tool_input", {})
    old, new = data.get("old_string", ""), data.get("new_string", "")
    path = s.root / data.get("file_path", "")
    # A later edit or rewrite can invalidate a previously verified replacement.
    if digest(str(path)) == draft.get("edited"):
        draft.pop("edited")
    if event.get("tool_name") != "Edit":
        return
    if (not path.is_relative_to(s.root) or ".." in path.parts or path.resolve() != path
            or not path.is_file() or path.suffix not in (".py", ".tsx", ".ts", ".js", ".jsx",
                                                        ".go", ".rs", ".java", ".rb", ".kt", ".swift")):
        return
    reg = locate(path.parent)
    if not reg or reg[0] != s.root:
        return
    preferred, previous = swap
    after = read_small(s.root, path)
    if (after and new and new in after and re.search(r"\b" + previous + r"\b", old)
            and re.search(r"\b" + preferred + r"\b", new)
            and not re.search(r"\b" + previous + r"\b", new)):
        draft["edited"] = digest(str(path))


def record(s, session, sid, reply):
    draft = session.pop("draft", None)
    sent = session.pop("pattern_sent", None)
    if not draft:
        return
    if draft.get("swap") and not draft.get("edited"):
        return
    shape = result_shape(reply)
    catalog = definitions(s)
    if sent:
        rule = catalog.get(sent)
        if not rule:
            return
        if rule["kind"] == "symbol":
            if draft.get("edited"):
                session["verified"][sent] = draft["edited"]
            return
        if shape == (rule["kind"], rule["labels"]) or (
                rule["kind"] == "choice" and shape and shape[0] == rule["labels"][0]):
            session["verified"][sent] = sid
        elif shape and s.rule(sent)["source"] == "learned":
            if s.vote(sent, "miss", sid, sid) >= 2:
                s.change(sent, "held", "two mismatching structured outcomes")
        return
    if not draft["explicit"]:
        choice = draft.get("choice")
        if not choice or not shape or shape[0] != choice or len(draft["topics"]) < 2:
            return
        s.metric("verified_choices")
        # Only the fixed format survives. Output keys need separate user evidence.
        session["durable"] = False
        save_pattern(s, session, sid, draft, catalog, "choice", [choice], draft["topics"])
        return
    if draft.get("edited"):
        kind, labels = "symbol", draft["swap"]
    elif shape:
        kind, labels = shape
        if draft.get("kinds") and kind.lower() not in draft["kinds"]:
            return
        # The requested list must appear in order, with no invented or reordered fields.
        sequence = [digest(w.lower()) for label in labels for w in label.split()]
        terms = [term for term in draft["terms"] if term != digest("and")]
        if not any(terms[i:i+len(sequence)] == sequence for i in range(len(terms))):
            return
    else:
        return
    # Do not learn assistant-invented labels or topics containing only field names.
    if not all(digest(w.lower()) in draft["terms"] for label in labels for w in label.split()):
        return
    remove = set(features(" ".join(labels)))
    topics = [w for w in draft["topics"] if w not in remove]
    if len(topics) < 2:
        return
    if draft.get("correction"):
        session["corrected"] = True
    save_pattern(s, session, sid, draft, catalog, kind, labels, topics)


def save_pattern(s, session, sid, draft, catalog, kind, labels, topics):
    plugins = session.get("observed_routes", [])
    if len(plugins) != 1:
        plugins = []
    matches = []
    aliases = []
    for name, rule in catalog.items():
        if (kind, labels) != (rule["kind"], rule["labels"]):
            continue
        score = overlap(set(topics), rule)
        # For unfamiliar vocabulary require an independently repeated, distinctive
        # result plus exactly the same single namespaced skill. Never mix scopes.
        if score >= 2 or (len(labels) >= 3 and len(plugins) == 1 and plugins == rule["plugins"]):
            matches.append((score, name))
    if matches:
        matches.sort(reverse=True)
        score, name = matches[0]
        if len(matches) > 1 and score == matches[1][0]:
            return
        row = s.rule(name)
        if row["state"] == "held" or row["source"] != "learned":
            return
        rule = catalog[name]
        if row["state"] != "candidate" or rule.get("aliases"):
            if score >= 2:
                session["wants"].append(name)
                session["verified"][name] = draft.get("edited", sid)
            return
        if s.sql("SELECT 1 FROM evidence WHERE name=? AND kind='support' AND (session=? OR artifact=?)",
                 (name, sid, draft.get("edited", sid))).fetchone():
            if score >= 2 and (session.get("durable") or draft.get("correction")):
                session["wants"].append(name)
                session["verified"][name] = draft.get("edited", sid)
            return
        if score >= 2:
            topics = [w for w in topics if w in rule["topics"]]
        else:
            aliases = [topics]
            topics = rule["topics"]
            s.metric("learned_aliases")
        plugins = sorted(set(plugins) & set(rule["plugins"]))
    elif len(catalog) < LIMIT:
        name = PREFIX + digest(json.dumps([kind, labels, topics]))[:12]
    else:
        return
    value = {"kind": kind, "labels": labels, "topics": topics, "plugins": plugins, "aliases": aliases}
    s.set("shape:" + name, json.dumps(value))
    session["wants"].append(name)
    session["verified"][name] = draft.get("edited", sid)
