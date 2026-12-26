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


def choose_format(project, env, server):
    """Answer only the synthetic format question through the CLI's SDK host."""
    question = "Which output format do you want?"
    fields = dict(question=question, header="Format", multiSelect=False, options=[
        dict(label="JSON", description="A JSON object"), dict(label="CSV", description="Comma-separated text")])
    server.actions = [("AskUserQuestion", {"questions": [fields]})]
    server.reply = '{"depot":"Lima","parcel":2}'
    args = ["claude", "-p", "--strict-mcp-config", "--tools", "AskUserQuestion", "--no-session-persistence",
            "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
            "--permission-prompt-tool", "stdio"]
    with subprocess.Popen(args, cwd=project, env=env, text=True, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        timer = threading.Timer(35, proc.kill)
        timer.start()
        try:
            def send(obj):
                proc.stdin.write(json.dumps(obj) + "\n")
                proc.stdin.flush()

            send(dict(type="user", message=dict(role="user", content="Prepare a shipment receipt.")))
            for line in proc.stdout:
                item = json.loads(line)
                if item["type"] == "control_request":
                    request = item["request"]
                    if request.get("tool_name") != "AskUserQuestion" or request["input"]["questions"] != [fields]:
                        raise RuntimeError("Unexpected request from local fixture")
                    updated = dict(request["input"], answers={question: "JSON"})
                    send(dict(type="control_response", response=dict(
                        subtype="success", request_id=item["request_id"],
                        response=dict(behavior="allow", updatedInput=updated))))
                if item["type"] == "result":
                    break
            proc.stdin.close()
            if proc.wait(timeout=10):
                raise RuntimeError("Choice fixture failed")
        finally:
            timer.cancel()
            if proc.poll() is None:
                proc.kill()


def main():
    with tempfile.TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Messages) as server:
        server.requests, server.matches = [], []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        root = Path(tmp).resolve()
        project = root / "demo"
        project.mkdir()
        env = dict(PATH=os.environ["PATH"], HOME=tmp, CLAUDE_CONFIG_DIR=tmp + "/config",
                   SKILLREFIT_HOME=tmp + "/store", SKILLREFIT_ANALYTICS="off", ANTHROPIC_API_KEY="test-only",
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


        for _ in range(2):
            choose_format(project, env, server)
        stats = json.loads(run(*ctl, "stats"))
        print("Format selections verified:", stats.get("verified_choices", 0))
        if stats.get("verified_choices") != 2:
            raise RuntimeError(("Missing choice events", stats))
        server.requests.clear()
        server.reply = "OK"
        run("claude", "--strict-mcp-config", "--tools", "", "--no-session-persistence",
            "-p", "Generate a shipping receipt.")
        if "Preferred format for this task: JSON" not in json.dumps(server.requests):
            raise RuntimeError("Choice was not delivered")
        print("PASS JSON selection reached the new session.")


if __name__ == "__main__":
    main()
