"""Decide when a newer lesson replaces an older one. Local rules, no model calls.

Only clear cases count: the same subject with a different choice, number or polarity.
A lesson about a narrower case is an exception, not a contradiction, so both stay.
"""
import re

# Choices where picking one means not picking the others.
ALTERNATIVES = [[(name, re.compile(rf"(?i)(?<![\w-])(?:{pattern})(?![\w-])")) for name, pattern in group] for group in (
    (("tabs", r"tabs?"), ("spaces", r"spaces?")),
    (("npm", "npm"), ("pnpm", "pnpm"), ("yarn", "yarn"), ("bun", "bun")),
    (("single", r"single[ -]quotes?"), ("double", r"double[ -]quotes?")),
    (("british", "british"), ("american", "american")),
    (("snake", r"snake[_ -]?case"), ("camel", r"camel[_ -]?case"),
     ("kebab", r"kebab[_ -]?case"), ("pascal", r"pascal[_ -]?case")),
    (("dark", r"dark (?:mode|theme)"), ("light", r"light (?:mode|theme)")),
    (("metric", "metric"), ("imperial", "imperial")),
    (("jest", "jest"), ("vitest", "vitest"), ("mocha", "mocha")),
    (("pytest", "pytest"), ("unittest", "unittest")),
    tuple((x, x) for x in ("english", "french", "german", "spanish", "italian", "portuguese", "hindi")),
)]
REJECTED = re.compile(r"(?i)\b(?:instead of|rather than|over|not|never|no|don['’]?t|do not|avoid|without|stop|from|replace)"
                      r"\s+(?:(?:use|using|the|with)\s+)*$")
NEGATIVE = re.compile(r"(?i)\b(?:never|not|no|avoid|without|stop)\b|n['’]t\b|\bdont\b")
FILLER = set("""alway never not avoid without stop don dont doesn please prefer instead rather than over switch
replace using just across every each repository repo""".split())


def stance(text, words):
    """What a lesson is about, and what it decides."""
    chosen, rejected, spans = set(), set(), []
    for number, group in enumerate(ALTERNATIVES):
        for name, pattern in group:
            for match in pattern.finditer(text):
                before = REJECTED.search(text[:match.start()])
                (rejected if before else chosen).add((number, name))
                spans.append((before.start() if before else match.start(), match.end()))
    rest = text
    for start, end in sorted(spans, reverse=True):
        rest = rest[:start] + " " + rest[end:]
    return {"about": frozenset(words(rest)) - FILLER, "chosen": chosen, "rejected": rejected - chosen,
            "negative": bool(NEGATIVE.search(rest)), "numbers": sorted(re.findall(r"\d+(?:\.\d+)*", rest))}


def subject(text, words):
    """Stored with each lesson, so recall only compares lessons about the same thing."""
    return " ".join(sorted(stance(text, words)["about"]))


def contradicts(a, b):
    if a["about"] != b["about"]:
        return False
    if a["chosen"] & b["rejected"] or b["chosen"] & a["rejected"]:
        return True
    for number in {n for n, _ in a["chosen"]} & {n for n, _ in b["chosen"]}:
        left = {name for n, name in a["chosen"] if n == number}
        right = {name for n, name in b["chosen"] if n == number}
        if len(left) == len(right) == 1 and left != right:
            return True
    return (a["chosen"] == b["chosen"] and bool(a["about"] or a["chosen"])
            and (a["negative"] != b["negative"]
                 or bool(a["numbers"] and b["numbers"] and a["numbers"] != b["numbers"])))


def similar(a, b):
    """One subject word differs on each side. Worth a question, never an automatic change."""
    return (a["chosen"] == b["chosen"] and bool(a["about"] & b["about"])
            and len(a["about"] - b["about"]) == len(b["about"] - a["about"]) == 1)


def current(rows, everything, words):
    """Hide lessons that a project lesson, or a newer lesson for the same skill, contradicts.

    `everything` is ordered newest first.
    """
    if not rows:
        return rows
    groups = {}
    for row in everything:
        groups.setdefault(row["subject"], []).append(row)

    def loses(row):
        group = groups[row["subject"]]
        if len(group) == 1:
            return False
        view, newer = stance(row["text"], words), True
        for other in group:
            if other["id"] == row["id"]:
                newer = False
                continue
            wins = (row["scope"] == "global" if other["scope"] != row["scope"]
                    else newer and other["skill"] == row["skill"])
            if wins and contradicts(view, stance(other["text"], words)):
                return True
        return False

    return [row for row in rows if not loses(row)]
