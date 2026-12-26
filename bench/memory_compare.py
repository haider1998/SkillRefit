"""Real CLI, synthetic memory snapshots and a loopback responder. No inference claims."""
from http.server import HTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from claude_smoke import Messages, PLUGIN

# Train and test on different items. Topic words and labels never overlap.
CASES = [
    ("shipment receipt", "JSON keys", ["depot", "parcel", "route"],
     '{"depot":"Lima","parcel":"x","route":"rail"}', "Prepare a shipment receipt for Cairo"),
    ("release digest", "Markdown headings", ["Highlights", "Blockers", "Outlook"],
     "## Highlights\nSearch\n## Blockers\nNone\n## Outlook\nMay", "Write a release digest for June"),
    ("parking permit", "CSV columns", ["bay", "plate", "expiry"],
     "bay,plate,expiry\nB,X,July", "Send a parking permit for lot B"),
    ("service handover", "table columns", ["Queue", "Owner", "Window"],
     "| Queue | Owner | Window |\n|---|---|---|\n| A | Jo | Day |", "Create the evening service handover"),
]
CONTROLS = ["Draft a shipment label", "Prepare a parking permit as plain text this time",
            "How are service outages handled?", "Explain a release digest without headings"]


def main():
    with tempfile.TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Messages) as server:
        server.requests = []
        server.matches = []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        project = Path(tmp) / "demo"
        memory = project / "memory"
        memory.mkdir(parents=True)
        env = dict(PATH=os.environ["PATH"], HOME=tmp, CLAUDE_CONFIG_DIR=tmp + "/config",
                   SKILLREFIT_HOME=tmp + "/store", SKILLREFIT_ANALYTICS="off", ANTHROPIC_API_KEY="test-only",
                   ANTHROPIC_BASE_URL="http://127.0.0.1:%s" % server.server_port,
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1",
                   DISABLE_TELEMETRY="1", NO_PROXY="127.0.0.1")

        def run(args):
            proc = subprocess.run(args, cwd=project, env=env, text=True, capture_output=True, timeout=40)
            if proc.returncode:
                raise RuntimeError((proc.returncode, proc.stderr[:200], proc.stdout[-300:]))
            return proc.stdout

        def query(plugin, prompt, reply="OK"):
            server.requests.clear()
            server.reply = reply
            flags = ["--plugin-dir", PLUGIN] if plugin else []
            settings = dict(autoMemoryEnabled=True, autoMemoryDirectory=str(memory))
            output = run(["claude", "--setting-sources", "", "--settings", json.dumps(settings),
                          "--strict-mcp-config", "--tools", "Read,Write,Edit", "--permission-mode", "dontAsk",
                          "--no-session-persistence", "--output-format", "stream-json", "--verbose",
                          "--include-hook-events", *flags, "-p", prompt])
            events = [json.loads(line) for line in output.splitlines()]
            result = next(e for e in events if e.get("type") == "result")
            assert not result["is_error"]
            requests = [json.dumps(r) for r in server.requests if prompt in json.dumps(r)]
            assert requests, "Missing initial task request"
            return requests[0], result["duration_ms"]

        print(run(["claude", "--version"]).strip(), flush=True)
        ctl = [sys.executable, "-I", "-S", PLUGIN / "scripts/control.py"]
        run([*ctl, "enable", "--adaptive", "--native-index", (memory / "MEMORY.md").resolve()])
        for topic, kind, labels, reply, _ in CASES:
            for n in (1, 2):
                prompt = f"For each {topic}, always use {kind} {', '.join(labels)}. Prepare item {n}."
                for arm in (False, True):
                    query(arm, prompt, reply)
        rules = json.loads(run([*ctl, "status"]))["rules"]
        print("Real Stop hooks produced", len(rules), "rules:", [r["state"] for r in rules], flush=True)
        assert len(rules) == len(CASES) and all(r["state"] == "trial" for r in rules)
        for condition in ("inline", "linked"):
            lines = ["Memory marker: REFIT_FIXTURE"]
            for i, (topic, kind, labels, _, _) in enumerate(CASES):
                fact = f"{topic}: {kind} {', '.join(labels)}"
                (memory / f"note{i}.md").write_text(fact)
                lines.append(fact if condition == "inline" else f"[{topic} preference](note{i}.md)")
            (memory / "MEMORY.md").write_text("\n".join(lines))
            for arm in (False, True):
                hits = reminders = control_reminders = 0
                times = []
                for i, prompt in enumerate([x[-1] for x in CASES] + CONTROLS):
                    request, duration = query(arm, prompt)
                    assert "REFIT_FIXTURE" in request, "Host did not load native memory"
                    times.append(duration)
                    delivered = "Project output convention" in request
                    if i < len(CASES):
                        hits += all(label in request for label in CASES[i][2])
                        reminders += delivered
                    else:
                        control_reminders += delivered
                print(json.dumps(dict(memory=condition, plugin=arm, tasks=len(CASES), first_request_hits=hits,
                                      added_reminders=reminders, controls=len(CONTROLS),
                                      control_reminders=control_reminders, duration_ms=times)), flush=True)
        print("Local engine counters", run([*ctl, "stats"]))


if __name__ == "__main__":
    main()
