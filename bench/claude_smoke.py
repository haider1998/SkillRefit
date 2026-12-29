"""Optional real Claude Code hook smoke test with an isolated loopback model stub."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/skillrefit"
FACT = "Admin tables in this project use compact density."


class Messages(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        payload = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        request = json.loads(payload or b"{}")
        if "messages" in request:
            self.server.matches.append(FACT in json.dumps(request["messages"]))
            if hasattr(self.server, "requests"):
                self.server.requests.append(request["messages"])
        reply = getattr(self.server, "reply", "OK")
        message = dict(id="msg_fixture", type="message", role="assistant", model="claude-sonnet-4-5",
                       content=[], stop_reason=None, stop_sequence=None,
                       usage=dict(input_tokens=1, output_tokens=1))
        events = [
            dict(type="message_start", message=message),
            dict(type="content_block_start", index=0, content_block=dict(type="text", text="")),
            dict(type="content_block_delta", index=0, delta=dict(type="text_delta", text=reply)),
            dict(type="content_block_stop", index=0),
            dict(type="message_delta", delta=dict(stop_reason="end_turn", stop_sequence=None),
                 usage=dict(output_tokens=1)),
            dict(type="message_stop"),
        ]
        if request.get("stream") and getattr(self.server, "actions", []):
            tool, arguments = self.server.actions.pop(0)
            events[1]["content_block"] = dict(type="tool_use", id=f"toolu_{len(self.server.actions)}",
                                               name=tool, input={})
            events[2]["delta"] = dict(type="input_json_delta", partial_json=json.dumps(arguments))
            events[4]["delta"]["stop_reason"] = "tool_use"
        self.send_response(200)
        if request.get("stream"):
            self.send_header("Content-Type", "text/event-stream")
            data = "".join("event: %s\ndata: %s\n\n" % (e["type"], json.dumps(e)) for e in events)
        else:
            self.send_header("Content-Type", "application/json")
            data = json.dumps({**message, "content": [dict(type="text", text=reply)], "stop_reason": "end_turn"})
        self.end_headers()
        self.wfile.write(data.encode())


def talk(command, cwd, env, prompts, settled, wait=30, kill=False):
    """A session that stays open, like a person's. `claude -p` alone ends background hooks when it exits."""
    process = subprocess.Popen([*command, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"],
                               cwd=cwd, env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               start_new_session=kill)
    lines = []
    reader = threading.Thread(target=lambda: lines.extend(process.stdout), daemon=True)
    reader.start()
    try:
        for number, prompt in enumerate(prompts, 1):
            process.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": prompt}}) + "\n")
            process.stdin.flush()
            began = time.time()
            while (sum('"type":"result"' in line for line in lines) < number or not settled(number)) and time.time() - began < wait:
                time.sleep(0.05)
    finally:
        if kill:  # Like closing the terminal window.
            os.killpg(process.pid, 9)
        process.stdin.close()
        try:
            process.wait(20)
        except subprocess.TimeoutExpired:
            process.kill()
    return "".join(lines)


def main():
    with tempfile.TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Messages) as server:
        server.matches = []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cwd = Path(tmp) / "demo"
        cwd.mkdir()
        env = dict(PATH=os.environ["PATH"], HOME=tmp, CLAUDE_CONFIG_DIR=tmp + "/config",
                   SKILLREFIT_HOME=tmp + "/store", SKILLREFIT_ANALYTICS="off", ANTHROPIC_API_KEY="test-only",
                   ANTHROPIC_BASE_URL="http://127.0.0.1:%s" % server.server_port,
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1",
                   DISABLE_TELEMETRY="1", NO_PROXY="127.0.0.1")
        for action in (["enable"], ["approve", "compact"]):
            subprocess.run([sys.executable, "-I", "-S", PLUGIN / "scripts/control.py", *action],
                           cwd=cwd, env=env, stdout=subprocess.DEVNULL, check=True)
        for prompt, want in [("Build an admin table", True), ("Build a marketing page", False)]:
            server.matches.clear()
            result = subprocess.run([shutil.which("claude"), "--plugin-dir", PLUGIN, "--tools", "",
                                     "--setting-sources", "", "--no-session-persistence", "-p", prompt],
                                    cwd=cwd, env=env, capture_output=True, text=True, timeout=35)
            if result.returncode or not server.matches or any(server.matches) != want:
                raise RuntimeError((result.returncode, result.stdout[:300], result.stderr[:300], server.matches))
            print("PASS", prompt, "reminder:", want)


if __name__ == "__main__":
    main()
