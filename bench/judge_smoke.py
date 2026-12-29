"""Real Claude Code CLI, scripted model: a plain sentence is judged in the background and used in the next session.

No API key or cost. It proves the path, not the judgement. For that see bench/what_to_learn.py.
"""
from contextlib import closing
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from claude_smoke import Messages, PLUGIN

RULE = {"rule": "No stock photos in decks.", "skills": ["slides"], "this_project": False}


class Server(Messages):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        request = json.loads(raw or b"{}")
        judge = "You read what a user typed" in json.dumps(request.get("system", ""))
        server = self.server
        with server.lock:
            if judge:
                server.judged.append((request.get("model"), len(raw), [t.get("name") for t in request.get("tools", [])]))
                last = json.dumps(request["messages"][-1])
                server.actions = [] if "tool_result" in last else [("StructuredOutput", RULE)]
            elif "messages" in request:
                server.seen.append(json.dumps(request["messages"]))
                server.actions = [server.main.pop(0)] if server.main and request.get("tools") else []
            self.rfile = __import__("io").BytesIO(raw)
            super().do_POST()


def main():
    claude = os.environ.get("CLAUDE_BIN") or shutil.which("claude")
    with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), Server) as server:
        server.lock, server.matches, server.judged, server.seen, server.main = threading.Lock(), [], [], [], []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = dict(PATH=os.environ["PATH"], HOME=tmp, CLAUDE_CONFIG_DIR=tmp + "/config", SKILLREFIT_HOME=tmp + "/store",
                   ANTHROPIC_API_KEY="test-only", ANTHROPIC_BASE_URL="http://127.0.0.1:%s" % server.server_port,
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1", DISABLE_TELEMETRY="1",
                   SKILLREFIT_REFLECT="force", SKILLREFIT_JUDGE="on", NO_PROXY="127.0.0.1")

        def run(name, prompt, *main):
            cwd = Path(tmp) / name
            (cwd / ".git").mkdir(parents=True)
            skill = cwd / ".claude/skills/slides"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: slides\ndescription: Make slides\n---\nMake slides.\n")
            server.seen.clear()
            server.main = list(main)
            began = time.time()
            result = subprocess.run([claude, "--plugin-dir", PLUGIN, "--tools", "Skill", "--allowedTools", "Skill",
                                     "--setting-sources", "project", "--no-session-persistence", "-p", prompt],
                                    cwd=cwd, env=env, capture_output=True, text=True, timeout=60)
            if result.returncode or not server.seen:
                sys.exit(f"FAIL {result.returncode} {result.stdout[:400]} {result.stderr[:400]}")
            return "".join(server.seen), time.time() - began

        def rows():
            with closing(sqlite3.connect(tmp + "/store/lessons/lessons.db", timeout=5)) as db:
                return (db.execute("SELECT text,skill,status FROM lessons").fetchall(),
                        dict(db.execute("SELECT k,v FROM settings").fetchall()))

        _, first = run("one", "Make the launch deck. Our decks have no stock photos.", ("Skill", {"skill": "slides"}))
        ended = time.time()
        while "judge_works" not in rows()[1] and time.time() - ended < 30:
            time.sleep(0.2)
        waited = time.time() - ended
        lessons, settings = rows()
        print("judge requests (model, bytes, tools):", server.judged, "settings:", {k: v for k, v in settings.items() if "judge" in k})
        print(f"first session {first:.1f} s, background answer {waited:.1f} s later")
        if lessons != [("No stock photos in decks.", "slides", "active")]:
            sys.exit(f"FAIL saved: {lessons}")
        print("PASS a plain sentence was judged in the background and saved for its skill")
        if "No stock photos" not in run("two", "Quarterly numbers please")[0]:
            sys.exit("FAIL not used in the next session")
        print("PASS a new session in another project gets it")


if __name__ == "__main__":
    main()
