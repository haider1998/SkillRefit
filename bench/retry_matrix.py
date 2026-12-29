"""Offline prompt-hook comparison. Each row starts with an isolated project."""
import argparse
from collections import Counter
import json
from pathlib import Path
import tempfile

from scenarios import Project

# Keep misses visible. Group by the intended user task, not by matching tokens.
CASES = {
    "test": [
        "Run the tests", "Run the test suite", "Execute tests",
        "Run unit tests for the checkout module", "Rerun the failing tests",
        "Run all tests before merging",
    ],
    "override": ["Run npm test", "Use npm to run the tests", "Run the tests with yarn"],
    "unrelated": ["Draft a release summary", "Explain the login flow", "Review the CSS"],
    "changed": ["manager switched", "manager removed", "conflicting lockfile"],
}


def probe(group, case, retry):
    with tempfile.TemporaryDirectory() as tmp:
        app = Project(Path(tmp).resolve(), "checkout", "--adaptive")
        manifest = app.path / "package.json"
        manifest.write_text(json.dumps({"packageManager": "pnpm@10.0.0"}), encoding="utf-8")
        app.event("work", "UserPromptSubmit", prompt="Check the latest fix.")
        app.event("work", "PostToolUseFailure", tool_name="Bash", error="Exit code 1",
                  tool_input={"command": "npm test"})
        if retry:
            app.event("work", "PostToolUse", tool_name="Bash", tool_input={"command": "pnpm test"})
        app.event("work", "Stop")
        if case == "manager switched":
            manifest.write_text('{"packageManager":"npm@10.0.0"}', encoding="utf-8")
        elif case == "manager removed":
            manifest.write_text("{}", encoding="utf-8")
        elif case == "conflicting lockfile":
            (app.path / "package-lock.json").write_text("{}", encoding="utf-8")
        app.event("fresh", "SessionStart")
        prompt = "Run the tests" if group == "changed" else case
        hint = app.event("fresh", "UserPromptSubmit", prompt=prompt)
        if hint and hint != "The project's package manager is pnpm.":
            raise AssertionError((case, hint))
        return bool(hint)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check published counts for drift")
    args = parser.parse_args()
    results = {}
    for group, cases in CASES.items():
        counts = Counter()
        for case in cases:
            pair = [probe(group, case, retry) for retry in (False, True)]
            print(case, *("pnpm" if h else "-" for h in pair), sep=" | ")
            counts.update(i for i, hint in enumerate(pair) if hint)
        results[group] = counts[0], counts[1], len(cases)
        print(f"{group}: failure only {counts[0]}/{len(cases)}, with retry {counts[1]}/{len(cases)}")

    published = {"test": (0, 3, 6), "override": (0, 0, 3),
                 "unrelated": (0, 0, 3), "changed": (0, 0, 3)}
    if args.check and results != published:
        raise SystemExit(f"Review the published retry matrix and update its counts: {results}")


if __name__ == "__main__":
    main()
