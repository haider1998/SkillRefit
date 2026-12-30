"""Do rules learned from the user come back, with and without the search words Haiku writes when it saves one?

The other recall benches give each lesson hand-picked words. A learned rule has only its own, so this saves the same
rules the way the plugin does. `recall-learned.json` holds two sets of 20 cases, whose requests share no word with the
rule, each with a near miss that does. It also holds Haiku's words from live runs on 2026-12-31. How the words are used
was chosen among five ways on the first set. The second was written after that, so it is blind for the words. The
search for a longer list was chosen after seeing both. `others` are rules Haiku wrote for `what_to_learn.py`, to fill
the store. `--check` fails if the words find fewer rules, or bring more wrong ones, than going without.
"""
from contextlib import closing
import json
import os
from pathlib import Path
import sys
import tempfile

import lessons_recall
import recall_challenge
import recall_followups
import recall_frontend_testing
import judge
import lessons

DATA = json.loads((Path(__file__).parent / "recall-learned.json").read_text(encoding="utf-8"))


def main():
    rules, asks, near = [], [], list(lessons_recall.UNRELATED)
    for rule, _, *both in lessons_recall.CASES:
        asks += [(ask, len(rules)) for ask in both]
        rules.append(rule)
    for (rule, _, ask, miss), (other, control) in zip(recall_challenge.CASES, recall_followups.PROBES):
        asks += [(ask, len(rules)), (other, len(rules))]
        near += [miss, control]
        rules.append(rule)
    for rule, _, ask, other, miss, _ in recall_frontend_testing.CASES:
        asks += [(ask, len(rules)), (other, len(rules))]
        near.append(miss)
        rules.append(rule)
    sets = [("earlier cases", asks, near)]
    for name in ("new", "blind"):
        sets.append((name + " cases", [(ask, len(rules) + number) for number, (_, ask, _) in enumerate(DATA[name])],
                     [miss for *_, miss in DATA[name]]))
        rules += [rule for rule, *_ in DATA[name]]
    haiku = DATA["words"] + DATA["blind_words"] + [more for _, more in DATA["others"]]
    rules += [rule for rule, _ in DATA["others"]]
    results = []
    for title, words in (("rule only", [""] * len(rules)), ("with Haiku's words", haiku)):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            os.environ["SKILLREFIT_HOME"] = tmp + "/data"
            with closing(lessons.connect()) as db:
                ids = [lessons.add(db, rule) for rule in rules]
                for ident, more in zip(ids, words, strict=True):
                    judge.expect(db, ident, more)
                rows = db.execute("SELECT * FROM lessons").fetchall()
                for name, wanted, misses in sets:
                    got = [{row["id"] for row in lessons.relevant(db, "", ask)} for ask, _ in wanted]
                    found = sum(ids[number] in back for back, (_, number) in zip(got, wanted))
                    extra = sum(len(back - {ids[number]}) for back, (_, number) in zip(got, wanted))
                    wrong = sum(bool(lessons.relevant(db, "", ask)) for ask in misses)
                    results.append((found, -extra, -wrong))
                    print(f"{title}, {name}: {found}/{len(wanted)} found, {extra} other rules alongside, "
                          f"{wrong}/{len(misses)} unrelated requests got a rule")
                    first = sum(ids[number] in {row["id"] for row in lessons.nearest(rows, ask)} for ask, number in wanted)
                    print(f"    among the {lessons.MAX_SHOWN} closest of {len(rows)} rules, for Claude to choose: {first}/{len(wanted)}")
    if "--check" in sys.argv and any(b < a for i in range(3) for a, b in zip(results[i], results[i + 3])):
        sys.exit("Search words made recall worse")


if __name__ == "__main__":
    main()
