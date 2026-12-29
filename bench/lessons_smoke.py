"""Real Claude Code CLI and curl, scripted model, fake corporate proxy. No API key or cost."""
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

sys.path.insert(0, str(Path(__file__).resolve().parent))
from claude_smoke import Messages, PLUGIN, talk

URL = "http://orders.internal.invalid/orders"


class Server(Messages):
    def do_GET(self):  # Plays the proxy: the internal host resolves only through it.
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"orders": []}')


def main():
    claude = os.environ.get("CLAUDE_BIN") or shutil.which("claude")
    with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), Server) as server:
        server.matches, server.requests = [], []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        proxy = "http://127.0.0.1:%s" % server.server_port
        env = dict(PATH=os.environ["PATH"], HOME=tmp, CLAUDE_CONFIG_DIR=tmp + "/config",
                   SKILLREFIT_HOME=tmp + "/store", ANTHROPIC_API_KEY="test-only",
                   ANTHROPIC_BASE_URL=proxy, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
                   DISABLE_AUTOUPDATER="1", SKILLREFIT_REFLECT="force", SKILLREFIT_JUDGE="off", DISABLE_TELEMETRY="1", NO_PROXY="127.0.0.1")

        def run(name, prompt, actions=(), settled=None):
            cwd = Path(tmp) / name
            (cwd / ".git").mkdir(parents=True)
            server.requests.clear()
            server.actions = list(actions)
            command = [claude, "--plugin-dir", PLUGIN, "--tools", "Bash", "--allowedTools", "Bash(curl *),Bash(python3 *)", "--permission-mode", "default",
                 "--setting-sources", "", "--no-session-persistence"]
            if settled:  # Learning runs in a background hook, so the session has to stay open.
                talk(command, cwd, env, [prompt], lambda n: settled(json.dumps(server.requests)))
                return json.dumps(server.requests)
            result = subprocess.run([*command, "-p", prompt], cwd=cwd, env=env, capture_output=True, text=True, timeout=90)
            if result.returncode or not server.requests:
                raise RuntimeError((result.returncode, result.stdout[:500], result.stderr[:500]))
            return json.dumps(server.requests)

        def check(label, passed):
            print("PASS" if passed else "FAIL", label)
            if not passed:
                sys.exit(1)

        seen = run("orders", "Fetch the orders", [
            ("Bash", {"command": f"curl -sS --max-time 5 {URL}"}),
            ("Bash", {"command": f"curl -sS --max-time 5 -x {proxy} {URL}"})])
        check("failure then proxy fix is learned", "saved lesson" in seen)
        cli = [sys.executable, str(PLUGIN / "scripts/lessons.py")]
        rows = json.loads(subprocess.check_output([*cli, "list"], env=env))
        check("no approval needed", [(r["status"], r["scope"]) for r in rows] == [("active", "global")])
        check("another project gets the proxy before its first call",
              "need the proxy " + proxy in run("invoices", "Fetch the invoices"))

        script = PLUGIN / "scripts/lessons.py"
        seen = run("billing", "No, invoices must show GST as a separate line", settled=lambda seen: "SkillRefit reflection" in seen)
        check("a correction triggers one reflection", "SkillRefit reflection" in seen)

        seen = run("tax", "Actually, round GST to two decimals on each invoice line", [
            ("Bash", {"command": f'python3 "{script}" add "Round GST to two decimals per invoice line." '
                                 '--when "gst invoice" --quote "round GST to two decimals on each invoice line"'})])
        rows = json.loads(subprocess.check_output([*cli, "list"], env=env))
        check("a lesson quoted from the user saves as active inside Claude Code",
              any("two decimals" in r["text"] and r["status"] == "active" for r in rows))


if __name__ == "__main__":
    main()
