"""Replay the exact guide prompts. No public skill, network or Claude account required."""
from pathlib import Path
import sys
import tempfile

from scenarios import Project

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from catalog import recipes


def main():
    with tempfile.TemporaryDirectory() as tmp:
        project = Project(Path(tmp).resolve(), "examples", "--adaptive")
        cases = list(recipes())
        for row in cases:
            for n in ("1", "2"):
                sid = row["skill"] + n
                project.event(sid, "UserPromptSubmit", prompt=row["prompt"])
                project.event(sid, "Stop", last_assistant_message=row["reply"])
        for row in cases:
            print(row["skill"])
            project.check(row["query"], ", ".join('"' + x + '"' for x in row["labels"]), row["skill"])
            project.check(row["exception"], None, "exception-" + row["skill"])
        project.check("Write a birthday invitation.", None, "unrelated")


if __name__ == "__main__":
    main()
