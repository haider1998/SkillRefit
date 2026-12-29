"""Measure fresh hook processes, both engines, on an isolated synthetic project."""
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/skillrefit/scripts"


def main(n=30):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        env = dict(os.environ, SKILLREFIT_HOME=str(root / "store"), SKILLREFIT_ANALYTICS="off", SKILLREFIT_OFF="")
        common = dict(cwd=root, env=env, text=True, capture_output=True, check=True)
        for action in (["enable"], ["approve", "compact"]):
            subprocess.run([sys.executable, "-I", "-S", SCRIPTS / "control.py", *action], **common)
        samples = {}
        for i in range(n):
            total = 0
            for kind, extra in [
                ("UserPromptSubmit", {"prompt": "Create an admin table"}),
                ("PostToolUse", {"tool_name": "Skill", "tool_input": {"skill": "ui:design"}}),
                ("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": "git status"}}),
                ("Stop", {}),
            ]:
                raw = json.dumps(dict(session_id=str(i), cwd=str(root), hook_event_name=kind, **extra))
                start = time.perf_counter()
                result = subprocess.run([sys.executable, "-I", "-S", SCRIPTS / "run.py"], input=raw, **common)
                ms = (time.perf_counter() - start) * 1000
                if kind == "UserPromptSubmit" and "compact" not in result.stdout:
                    raise RuntimeError("Missing reminder")
                total += ms
                samples.setdefault(extra.get("tool_name", kind), []).append(ms)
                samples.setdefault("all hooks", []).append(ms)
            samples.setdefault("task", []).append(total)
        for name, times in samples.items():
            p95 = sorted(times)[math.ceil(0.95 * len(times)) - 1]
            print(f"{name:<18} n={len(times):3} p50={statistics.median(times):6.1f} ms p95={p95:6.1f} ms")


if __name__ == "__main__":
    main()
