"""Install into a disposable local Claude project. Fresh CLI launches use no --plugin-dir."""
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
        server.requests, server.matches = [], []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        root = Path(tmp).resolve()
        project = root / "demo"
        project.mkdir()
        env = dict(PATH=os.environ["PATH"], HOME=tmp, CLAUDE_CONFIG_DIR=tmp + "/config",
                   SKILLREFIT_HOME=tmp + "/store", ANTHROPIC_API_KEY="test-only",
                   ANTHROPIC_BASE_URL="http://127.0.0.1:%s" % server.server_port,
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1",
                   DISABLE_TELEMETRY="1", NO_PROXY="127.0.0.1")

        def run(*args, cwd=project):
            p = subprocess.run(args, cwd=cwd, env=env, text=True, capture_output=True, timeout=40)
            if p.returncode:
                raise RuntimeError((p.returncode, p.stdout[:400], p.stderr[:400]))
            return p.stdout

        ctl = [sys.executable, "-I", "-S", PLUGIN / "scripts/control.py"]
        run(*ctl, "enable", "--adaptive")
        print(run("claude", "plugin", "marketplace", "add", PLUGIN.parents[1], "--scope", "local"))
        print(run("claude", "plugin", "install", "skillrefit@skillrefit", "--scope", "local"))
        for prompt, reply, expected in [
            ("From now on, for meeting recaps use headings Decisions, Next Steps and Owners.",
             "## Decisions\nBlue\n## Next Steps\nOrder fabric\n## Owners\nMaya", False),
            ("Prepare meeting minutes.", "OK", True),
            ("Prepare meeting minutes in plain text.", "OK", False),
        ]:
            server.reply = reply
            server.requests.clear()
            run("claude", "--strict-mcp-config", "--tools", "", "--no-session-persistence", "-p", prompt)
            requests = [json.dumps(r) for r in server.requests if prompt in json.dumps(r)]
            if not requests or ('Project output convention' in requests[0]) != expected:
                raise RuntimeError(("Unexpected delivery", prompt, run(*ctl, "stats")))
            print("PASS", prompt, "reminder:", expected)


if __name__ == "__main__":
    main()
