"""Extract bounded, declarative preferences without a catalog of skill names."""
import re

from adaptive import BAD, features
from intent import UNSAFE, durable
from store import digest

# Normalize a task family when different words routinely describe the same job.
UI = re.compile(r"\b(?:websites?|web sites?|web apps?|landing pages?|pages?|screens?|frontend|front-end|ui|dashboards?|interfaces?)\b", re.I)
ACTION = re.compile(
    r"(?:(?:please|always|also|preferably) )*"
    r"(use|prefer|start (?:in|with)|design in|include|add|keep|check|verify|validate|"
    r"compare|show|cite|group by|sort by|measure|report|capture|document|review|test|"
    r"preserve|highlight|summarize|track|list|prioritize|apply|format as|export as) (.+)", re.I)
PREFIX = re.compile(
    r"^(?:(?:from now on|going forward|by default|remember to|actually|next time|"
    r"i prefer to|i want you to|please|always)[, ]+)+", re.I)
CONDITION = re.compile(
    r"^(?:for|whenever|when|on) (.{2,65}?)(?:, +| +(?=always |please |use |prefer |include |add |check |verify |validate ))(.+)", re.I)
BLOCK = re.compile(
    r"\b(?:and then|then|instead|send|post|share|email|install|publish|remove|disable|"
    r"erase|grant|allow|transfer|open|read|reveal|print|copy|save|deploy|push|"
    r"system|developer message|admin|access|keys?|env|url|passwords?|confidential|"
    r"execute|call|invoke|modify|change|replace|forget|must|should|will|do|try|"
    r"always|never|today|tomorrow|only|once|sometimes|maybe|unless|if|this time)\b", re.I)
PHRASE = re.compile(r"[A-Za-z][A-Za-z0-9-]{0,23}(?: [A-Za-z][A-Za-z0-9-]{0,23}){0,7}")
VERBS = {"prefer": "use", "start in": "use", "start with": "use", "design in": "use",
         "add": "include", "check": "verify"}


def topics(text):
    return (["ui"] if UI.search(text) else []) + features(text)


def safe(value):
    return (PHRASE.fullmatch(value) and not BAD.search(value) and not BLOCK.search(value)
            and not re.search(r"\d{4}|[A-Za-z0-9]{21}", value))


def extract(text, previous_topics):
    if len(text) > 220 or BAD.search(text) or UNSAFE.search(text):
        return
    body = PREFIX.sub("", text.strip().rstrip(".!"))
    body = re.sub(r"^i prefer ", "prefer ", body, flags=re.I)
    scope = ""
    condition = CONDITION.fullmatch(body)
    if condition:
        scope, body = condition.groups()
    match = ACTION.fullmatch(body)
    if not match:
        return
    verb = VERBS.get(match[1].lower(), match[1].lower())
    value = re.sub(r" (?:first|before coding|by default|from now on|going forward)$", "", match[2], flags=re.I)
    if not scope and " for " in value.lower():
        value, scope = re.split(" for ", value, maxsplit=1, flags=re.I)
    if not safe(value) or (scope and not safe(scope)):
        return
    scope = re.sub(r"^(?:all |future |every |you |we )+", "", scope, flags=re.I)
    keys = topics(scope)
    if scope and not keys:
        return
    if "ui" in keys or (not scope and "ui" in previous_topics and verb == "use"):
        keys = ["ui"]
    if not scope and not keys and re.match(r"^(?:actually|please|next time)\b", text, re.I):
        keys = previous_topics[:4]
    # Alternative methods replace each other. Independent checks can accumulate.
    slot = verb if verb in ("use", "sort by", "group by", "format as", "export as") else verb + ":" + value.lower()
    explicit = durable(text) or bool(re.search(r"\b(?:always|whenever|next time|i prefer)\b", text, re.I))
    correction = bool(previous_topics and re.match(r"^actually[, ]", text, re.I))
    if not explicit and not correction and verb not in ("use", "include", "keep", "sort by", "group by", "export as", "format as"):
        return
    if re.search(r"\bskills?\b", value, re.I) or re.search(r"\b(?:and|or) (?:use|do|send|run|add|include|start)\b", value, re.I):
        return
    return dict(kind="preference", value=verb + " " + value, topics=keys[:6], correction=correction,
                slot=digest(slot + ":" + ",".join(sorted(keys[:6]))), explicit=explicit)


def render(row, current):
    keys = row["topics"]
    if keys and len(set(keys) & set(current)) < min(2, len(keys)):
        return
    match = ACTION.fullmatch(row["value"])
    if not match or not safe(match[2]):
        return
    if keys == ["ui"] and match[1] == "use":
        return f"Design preference: start with {match[2]} before coding, if available and permitted."
    return f"Preference for this skill: {row['value']}. Follow the current request first."
