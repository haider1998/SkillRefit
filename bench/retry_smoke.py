"""Ask the actual CLI to handle a repeated failed tool call in a disposable project."""
from http.server import HTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from claude_smoke import Messages, PLUGIN


def main():
    with tempfile.TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Messages) as server:
        server.matches, server.requests = [], []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        project = Path(tmp).resolve() / "demo"
        project.mkdir()
        env = dict(PATH=os.environ["PATH"], HOME=tmp, CLAUDE_CONFIG_DIR=tmp + "/config",
                   SKILLREFIT_HOME=tmp + "/store", SKILLREFIT_ANALYTICS="off", ANTHROPIC_API_KEY="test-only",
                   ANTHROPIC_BASE_URL="http://127.0.0.1:%s" % server.server_port,
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1",
                   DISABLE_TELEMETRY="1", NO_PROXY="127.0.0.1")
        def run(*args):
            return subprocess.run(args, cwd=project, env=env, text=True, capture_output=True,
                                  timeout=40, check=True).stdout
        ctl = [sys.executable, "-I", "-S", PLUGIN / "scripts/control.py"]
        run(*ctl, "enable", "--adaptive", "--remember-paths")
        server.actions = [("Read", {"file_path": str(project / "missing.txt")})] * 2
        run("claude", "--plugin-dir", PLUGIN, "--setting-sources", "", "--strict-mcp-config",
                     "--tools", "Read", "--allowedTools", "Read(./missing.txt)", "--permission-mode", "dontAsk",
                     "--no-session-persistence", "--include-hook-events", "--output-format", "stream-json",
                     "--verbose", "-p", "Check missing.txt")
        stats = json.loads(run(*ctl, "stats"))
        delivery = ["The same tool input failed twice" in json.dumps(req) for req in server.requests]
        print("Hook stats", stats, "reminder in requests", delivery)
        if stats.get("recovery_hints") != 1 or delivery != [False, False, True]:
            raise RuntimeError("Missing repeated failure feedback")


        # One isolated local skill and a single synthetic file. No shell tool.
        fixture = project / "fixture"
        (fixture / ".claude-plugin").mkdir(parents=True)
        (fixture / ".claude-plugin/plugin.json").write_text('{"name":"fixture","version":"1.0.0"}')
        skill = fixture / "skills/copyedit"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("---\ndescription: Revise a synthetic title.\n---\nImprove the title.")
        sample = project / "docs/sample.txt"
        sample.parent.mkdir()
        sample.write_text("old title")
        read = ("Read", {"file_path": str(sample)})
        edit = ("Edit", {"file_path": str(sample), "old_string": "old title", "new_string": "new title"})
        activate = ("Skill", {"skill": "fixture:copyedit"})

        def session(actions):
            server.requests.clear()
            server.actions = actions
            run("claude", "--plugin-dir", PLUGIN, "--plugin-dir", fixture, "--setting-sources", "",
                "--strict-mcp-config", "--tools", "Skill,Read,Edit", "--allowedTools",
                "Skill(fixture:copyedit)", "Read(./docs/sample.txt)", "Read(./wrong/sample.txt)", "Edit(./docs/sample.txt)",
                "--permission-mode", "dontAsk", "--no-session-persistence", "-p", "Check the title in sample.txt.")
            return [json.dumps(r) for r in server.requests]

        first = session([activate, ("Read", {"file_path": str(project / "wrong/sample.txt")}), read, edit])
        status = json.loads(run(*ctl, "status"))
        print("Recovered title:", sample.read_text() == "new title", "rules:", len(status["rules"]))
        if not status["rules"] or sample.read_text() != "new title":
            print(run(*ctl, "stats"), [r[-300:] for r in first])
            raise RuntimeError("No verified edit recovery")
        second = session([activate])
        if len(second) < 2 or "Previously verified project file for this skill" in second[0] or "Previously verified project file for this skill" not in second[-1]:
            raise RuntimeError("No scoped follow-up")
        if "docs/sample.txt" not in second[-1]:
            raise RuntimeError("No verified relative path in the reminder")
        print("PASS New Claude process received docs/sample.txt on skill invocation.")


if __name__ == "__main__":
    main()
