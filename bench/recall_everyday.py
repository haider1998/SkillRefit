"""What Claude is told, message by message, in everyday use: the right lesson, wrong ones, or nothing.

69 rules and search words that Haiku wrote for `what_to_learn.py` (`others` in recall-learned.json), and ordinary
requests in recall-everyday.json, each with every rule that fits it. `tuning` chose the matching. `final` was
written after that, before its only run. Each request is the first message of a session, through the real hook code.
A reminder is what Claude is told to apply. An offer is what it may use if it fits. `--check` fails if either
gets worse. `--root DIR` tests another copy of SkillRefit.
"""
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[sys.argv.index("--root") + 1]) if "--root" in sys.argv else HERE.parent
sys.path.insert(0, str(ROOT / "plugins/skillrefit/scripts"))
import judge
import lessons

RULES = json.loads((HERE / "recall-learned.json").read_text(encoding="utf-8"))["others"]
ASKED = json.loads((HERE / "recall-everyday.json").read_text(encoding="utf-8"))
# Few: all rules fit the list Claude gets at the start. Many: other rules fill it, so these must be found.
FILL = ["Zq{0}a vx{0}b wk{0}c jq{0}d".format(chr(97 + n % 26) + chr(97 + n // 26)) + " unrelated filler" * 4 for n in range(60)]
FLOOR = [(30, -12, -3), (30, -12, -3), (24, -1, 0), (20, -1, 0)]  # Has a right one, wrong reminders, disturbed.


def measure(name, many):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        (Path(tmp) / "p/.git").mkdir(parents=True)
        os.environ.update(SKILLREFIT_HOME=tmp + "/data", HOME=tmp, SKILLREFIT_JUDGE="off", CLAUDE_CONFIG_DIR=tmp + "/none")
        with closing(lessons.connect()) as db:
            number = {}
            for place, (rule, more) in enumerate(RULES):
                ident = lessons.add(db, rule)
                number.setdefault(ident, place)
                if hasattr(judge, "expect"):
                    judge.expect(db, ident, more)
            if many:
                for rule in FILL:
                    lessons.add(db, rule)
            db.commit()
        os.environ["SKILLREFIT_REFLECT"] = "off"

        def told(session, kind, **data):
            event = dict(cwd=str(Path(tmp).resolve() / "p"), session_id=session, hook_event_name=kind, **data)
            with closing(lessons.connect()) as db, db:
                reply = lessons.handle(db, event)
            text = reply if isinstance(reply, str) else json.dumps(reply, ensure_ascii=False).replace("\\n", "\n")
            firm, _, offer = text.partition("Other saved lessons")
            nonlocal size
            size += len(text) if kind == "UserPromptSubmit" else 0
            return [[number[i] for i in re.findall(r"- \[(\w{8})\]", part) if i in number] for part in (firm, offer)]

        helped = seen = right = wrong = disturbed = offered = size = 0
        for place, (ask, fits) in enumerate(ASKED[name]["related"]):
            start = told(f"r{place}", "SessionStart", source="startup")[1]
            firm, offer = told(f"r{place}", "UserPromptSubmit", prompt=ask)
            helped += bool(set(firm) & set(fits))
            seen += bool(set(firm + offer + start) & set(fits))
            right += len(set(firm) & set(fits))
            wrong += len(set(firm) - set(fits))
        for place, ask in enumerate(ASKED[name]["unrelated"]):
            told(f"u{place}", "SessionStart", source="startup")
            firm, offer = told(f"u{place}", "UserPromptSubmit", prompt=ask)
            disturbed += bool(firm)
            offered += len(offer)
    total, others = len(ASKED[name]["related"]), len(ASKED[name]["unrelated"])
    print(f"{name}, {'many' if many else 'few'} lessons: Claude has a right one {seen}/{total}, reminded of one {helped}/{total}. "
          f"Reminders {right} right, {wrong} wrong. Unrelated requests with a reminder {disturbed}/{others}, offers {offered / others:.1f} each. "
          f"{size / (total + others):.0f} characters added per request")
    return seen, -wrong, -disturbed


def main():
    got = [measure(name, many) for name in ("tuning", "final") for many in (False, True)]
    if "--check" in sys.argv and any(now < least for row, floor in zip(got, FLOOR) for now, least in zip(row, floor)):
        sys.exit("Everyday recall got worse")


if __name__ == "__main__":
    main()
