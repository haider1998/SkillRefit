"""Real Claude Code: install a plugin skill, save a lesson, update the plugin, call the skill."""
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
from claude_smoke import Messages, PLUGIN


def main():
    claude = os.environ.get("CLAUDE_BIN") or shutil.which("claude")
    with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), Messages) as server:
        server.matches, server.requests = [], []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        tmp = Path(tmp).resolve()
        market, project = tmp / "market", tmp / "project"
        plugin = market / "p"
        for folder in (market / ".claude-plugin", plugin / ".claude-plugin", plugin / "skills/report", project / ".git"):
            folder.mkdir(parents=True)
        (market / ".claude-plugin/marketplace.json").write_text(json.dumps(
            {"name": "demo", "owner": {"name": "demo"}, "plugins": [{"name": "p", "source": "./p"}]}))

        def publish(version, body):
            (plugin / ".claude-plugin/plugin.json").write_text(json.dumps({"name": "p", "version": version}))
            (plugin / "skills/report/SKILL.md").write_text(
                f"---\nname: report\ndescription: Write reports\n---\n{body}\n")

        env = dict(PATH=os.environ["PATH"], HOME=str(tmp), CLAUDE_CONFIG_DIR=str(tmp / "config"),
                   SKILLREFIT_HOME=str(tmp / "store"), ANTHROPIC_API_KEY="test-only",
                   ANTHROPIC_BASE_URL="http://127.0.0.1:%s" % server.server_port,
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1",
                   DISABLE_TELEMETRY="1", NO_PROXY="127.0.0.1")
        options = dict(cwd=project, env=env, capture_output=True, text=True, timeout=90, check=True)
        cli = [sys.executable, str(PLUGIN / "scripts/lessons.py")]

        def session():
            server.requests.clear()
            server.actions = [("Skill", {"skill": "p:report"})]
            subprocess.run([claude, "--plugin-dir", PLUGIN, "--tools", "Skill", "--allowedTools", "Skill",
                            "--permission-mode", "default", "--setting-sources", "user",
                            "--no-session-persistence", "-p", "Do the weekly thing"], **options)
            return json.dumps(server.requests)

        def check(label, passed):
            print("PASS" if passed else "FAIL", label)
            if not passed:
                sys.exit(1)

        publish("1.0.0", "Write a short report.")
        subprocess.run([claude, "plugin", "marketplace", "add", str(market)], **options)
        subprocess.run([claude, "plugin", "install", "p@demo"], **options)
        subprocess.run([*cli, "add", "Put totals before details.", "--skill", "p:report"], **options)
        seen = session()
        check("skill call carries the lesson", "Put totals before details." in seen and "was updated" not in seen)
        publish("1.1.0", "Write a detailed report.\n\nPut summaries before details.")
        subprocess.run([claude, "plugin", "marketplace", "update", "demo"], **options)
        subprocess.run([claude, "plugin", "update", "p@demo"], **options)
        seen = session()
        check("lesson survives the update", "Put totals before details." in seen)
        check("the clash with the new version is named", "the skill says" in seen)
        publish("1.2.0", "Write a detailed report.\n\nPut totals before details.")
        subprocess.run([claude, "plugin", "marketplace", "update", "demo"], **options)
        subprocess.run([claude, "plugin", "update", "p@demo"], **options)
        check("no reminder once the skill says it itself", "SkillRefit lessons saved" not in session())
        review = subprocess.run([*cli, "review", "p:report"], **options).stdout
        check("review shows what changed", "+Put totals before details." in review)


if __name__ == "__main__":
    main()
