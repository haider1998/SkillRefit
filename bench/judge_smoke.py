"""Real Claude Code CLI, scripted model: rules, Haiku in a background hook, and Claude when Haiku cannot run.

No API key or cost. It proves the path, not the judgement. For that see bench/what_to_learn.py.
"""
from contextlib import closing
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from claude_smoke import Messages, PLUGIN, talk

NOTHING = {"rule": "", "skills": [], "this_project": False, "fixes": [], "same_as": "", "when": ""}


class Server(Messages):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        request = json.loads(raw or b"{}")
        judge = "You read what a user typed" in json.dumps(request.get("system", ""))
        server = self.server
        if judge and server.broken:
            server.judged.append(None)
            body = b'{"type":"error","error":{"type":"invalid_request_error","message":"Credit balance is too low"}}'
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        with server.lock:
            if judge:
                server.judged.append((request.get("model"), len(raw), [t.get("name") for t in request.get("tools", [])]))
                last = json.dumps(request["messages"][-1])
                time.sleep(server.slow)
                server.actions = [] if "tool_result" in last else [("StructuredOutput", server.answer)]
            elif "messages" in request:
                server.seen.append(json.dumps(request["messages"]))
                server.actions = [server.main.pop(0)] if server.main and request.get("tools") else []
            self.rfile = __import__("io").BytesIO(raw)
            super().do_POST()


def main():
    claude = os.environ.get("CLAUDE_BIN") or shutil.which("claude")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, ThreadingHTTPServer(("127.0.0.1", 0), Server) as server:
        server.lock, server.matches, server.judged, server.seen, server.main = threading.Lock(), [], [], [], []
        server.broken, server.answer, server.slow = False, {}, 0
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = dict(PATH=os.environ["PATH"], HOME=tmp, CLAUDE_CONFIG_DIR=tmp + "/config", SKILLREFIT_HOME=tmp + "/store",
                   ANTHROPIC_API_KEY="test-only", ANTHROPIC_BASE_URL="http://127.0.0.1:%s" % server.server_port,
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1", DISABLE_TELEMETRY="1",
                   SKILLREFIT_REFLECT="force", NO_PROXY="127.0.0.1")
        command = [claude, "--plugin-dir", PLUGIN, "--tools", "Skill,Bash", "--allowedTools", "Skill,Bash",
                   "--setting-sources", "project", "--no-session-persistence"]

        def rows(sql):
            with closing(sqlite3.connect(tmp + "/store/lessons/lessons.db", timeout=5)) as db:
                return db.execute(sql).fetchall()

        def session(name, prompts, settled, main=(), answer=None, kill=False):
            cwd = Path(tmp) / name
            skill = cwd / ".claude/skills/slides"
            if not skill.exists():
                (cwd / ".git").mkdir(parents=True)
                skill.mkdir(parents=True)
                (skill / "SKILL.md").write_text("---\nname: slides\ndescription: Make slides\n---\nMake slides.\n")
            server.seen.clear()
            server.main, server.answer = list(main), {**NOTHING, **(answer or {})}
            output = talk(command, cwd, env, prompts, settled, kill=kill)
            if not server.seen:
                sys.exit(f"FAIL no request: {output[:600]}")
            return "".join(server.seen)

        def check(label, passed, detail=""):
            print("PASS" if passed else "FAIL", label, "" if passed else detail)
            if not passed:
                sys.exit(1)

        lessons = "SELECT text,skill,scope FROM lessons WHERE status='active' ORDER BY rowid"
        rule = {"rule": "No stock photos in decks.", "skills": ["slides"]}
        seen = session("one", ["Make the launch deck. Our decks have no stock photos.", "Next slide"],
                       lambda n: rows(lessons), [("Skill", {"skill": "slides"})], rule)
        model, size, tools = server.judged[0]
        print(f"Haiku request: {model}, {size} bytes, tools {tools}")
        check("a plain sentence is judged in the background and saved for its skill",
              rows(lessons) == [("No stock photos in decks.", "slides", "global")], rows(lessons))
        check("the next message tells the user", "SkillRefit saved lesson" in seen)
        check("a new session in another project gets it",
              "No stock photos" in session("two", ["Quarterly numbers please"], lambda n: True))

        start, build = f"touch {tmp}/started", f"test -f {tmp}/started || (echo 'daemon is not running' >&2; exit 7)"
        fix = f"Run `{start}` first when the daemon is not running."
        asked = len(server.judged)
        session("three", ["Build it"], lambda n: len(rows(lessons)) > 1,
                [("Bash", {"command": "sh -c \"" + build + "\""}), ("Bash", {"command": start})], {"fixes": [fix]})
        check("a failure and what cured it reach Haiku, and the fix is saved for this project",
              len(server.judged) == asked + 1 and rows(lessons)[1:] == [(fix, "", str((Path(tmp) / "three").resolve()))], rows(lessons))

        titles = {"rule": "Keep every title under six words."}
        server.slow = 5
        session("four", ["/slides Keep every title under six words"], lambda n: len(server.judged) > asked + 1, answer=titles, kill=True)
        early = len(rows(lessons))
        time.sleep(6)
        server.slow = 0
        with closing(sqlite3.connect(tmp + "/store/lessons/lessons.db", timeout=5)) as db, db:
            left = db.execute("UPDATE queue SET ts=ts-600").rowcount
        session("five", ["/slides Now the agenda"], lambda n: not rows("SELECT count(*) FROM queue")[0][0], answer=titles if left else None)
        print("  after the kill:", "the message waited in the queue" if left else "the background hook finished by itself")
        check("closing Claude too early loses nothing", early == 2 and any("six words" in text for text, *_ in rows(lessons)),
              (early, left, rows(lessons)))

        server.broken = True
        seen = session("six", ["Make a page", "no, we never use grey text"], lambda n: n < 2 or "reflection" in "".join(server.seen))
        check("when Haiku cannot run, Claude is asked instead", "SkillRefit reflection" in seen)
        asked = len(server.judged)
        session("seven", ["Make a page", "no, we never use grey text"], lambda n: n < 2 or "reflection" in "".join(server.seen))
        check("and Haiku is left alone for a day", len(server.judged) == asked)


if __name__ == "__main__":
    main()
