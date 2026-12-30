"""Install from a real local Claude marketplace, then verify a skill update via actual hooks.

Also updates SkillRefit itself from an older version, through a plugin list on a local web server, as people do
from our website. A fresh install passes even when every update fails, so this step starts from an older copy.
Uses temporary Claude settings and disposable repositories. No model calls.
This proves installation, inventory, update and hook behavior, not model compliance.
"""
import functools
import http.server
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
LESSONS = ROOT / "plugins/skillrefit/scripts/lessons.py"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_update(run, claude, root):
    """Install an older copy from a web-hosted list, publish the current one, update, compare every file."""
    repo, web = root / "repo", root / "web"
    web.mkdir()
    source = ROOT / "plugins/skillrefit"
    target = repo / "plugins/skillrefit"
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__"))
    current = json.loads((source / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    listing = json.loads((ROOT / "site/marketplace.json").read_text(encoding="utf-8"))
    git = ("git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
           "-c", "core.autocrlf=false")

    def publish(version):
        (target / ".claude-plugin/plugin.json").write_text(json.dumps({**current, "version": version}), encoding="utf-8")
        run(*git, "add", "-A")
        run(*git, "commit", "-qm", version)
        listing["plugins"][0]["version"] = version
        listing["plugins"][0]["source"]["url"] = repo.as_uri()
        (web / "marketplace.json").write_text(json.dumps(listing), encoding="utf-8")

    # The same Git format as our repository, which is what broke updates from GitHub.
    run("git", "init", "-q", "--object-format=sha256", "-b", "main", str(repo))
    publish("0.0.1")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(web)))
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def installed():
        rows = json.loads(run(claude, "plugin", "list", "--json"))
        return next(row for row in rows if row["id"] == "skillrefit@skillrefit")

    try:
        run(claude, "plugin", "install", "skillrefit", "--marketplace",
            f"http://127.0.0.1:{server.server_port}/marketplace.json")
        assert installed()["version"] == "0.0.1"
        publish(current["version"])
        run(claude, "plugin", "update", "skillrefit@skillrefit")
        item = installed()
        assert item["version"] == current["version"] and item["enabled"], item
        for path in target.rglob("*"):
            if path.is_file():
                assert (Path(item["installPath"]) / path.relative_to(target)).read_bytes() == path.read_bytes(), path
    finally:
        server.shutdown()
        server.server_close()
    run(claude, "plugin", "marketplace", "remove", "skillrefit")
    print("PASS: SkillRefit updated from 0.0.1 to", item["version"], "through a web-hosted plugin list")


def main():
    claude = shutil.which("claude")
    if not claude:
        raise SystemExit("Claude Code CLI required")
    with tempfile.TemporaryDirectory(prefix="skillrefit-market-") as tmp:
        root = Path(tmp).resolve()
        project = root / "demo project"
        (project / ".git").mkdir(parents=True)
        config = root / "config"
        env = {**os.environ, "HOME": str(root), "USERPROFILE": str(root),
               "CLAUDE_CONFIG_DIR": str(config), "SKILLREFIT_HOME": str(root / "store"),
               "SKILLREFIT_ANALYTICS": "off", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
               "DISABLE_AUTOUPDATER": "1", "DISABLE_TELEMETRY": "1"}
        # Never use a real credential for this offline validation.
        env.pop("ANTHROPIC_API_KEY", None)
        env.pop("CLAUDECODE", None)

        def run(*args, payload=None):
            result = subprocess.run(args, cwd=project, env=env, capture_output=True,
                                    text=True, input=json.dumps(payload) if payload is not None else None,
                                    timeout=60, check=True)
            return result.stdout

        check_update(run, claude, root)
        run(claude, "plugin", "marketplace", "add", str(ROOT), "--scope", "local")
        run(claude, "plugin", "install", "skillrefit@skillrefit", "--scope", "local")
        inventory = json.loads(run(claude, "plugin", "list", "--json"))
        item = next(row for row in inventory if row["id"] == "skillrefit@skillrefit")
        assert item["enabled"] and item["scope"] == "local"
        installed = Path(item["installPath"])
        assert (installed / "hooks/hooks.json").exists()
        print("PASS: SkillRefit marketplace installed locally", item["version"])
        plugin = root / "market" / "reporter"
        (plugin / ".claude-plugin").mkdir(parents=True)
        (plugin / "skills/report").mkdir(parents=True)
        (plugin.parent / ".claude-plugin").mkdir()
        (plugin.parent / ".claude-plugin/marketplace.json").write_text(json.dumps({
            "name": "fixture", "owner": {"name": "fixture"},
            "plugins": [{"name": "reporter", "source": "./reporter"}]}), encoding="utf-8")

        def publish(version, body):
            (plugin / ".claude-plugin/plugin.json").write_text(json.dumps({
                "name": "reporter", "version": version}), encoding="utf-8")
            (plugin / "skills/report/SKILL.md").write_text(
                "---\nname: report\ndescription: Report\n---\n" + body, encoding="utf-8")

        def activate(sid):
            return run(sys.executable, "-I", "-S", str(LESSONS), "hook", payload={
                "cwd": str(project), "session_id": sid, "hook_event_name": "PostToolUse",
                "tool_name": "Skill", "tool_input": {"skill": "reporter:report"}})

        publish("1.0.0", "Write a short report.\n")
        run(claude, "plugin", "marketplace", "add", str(plugin.parent), "--scope", "local")
        run(claude, "plugin", "install", "reporter@fixture", "--scope", "local")
        ident = run(sys.executable, str(LESSONS), "add", "Put totals before details.",
                    "--skill", "reporter:report").split()[1]
        assert "Put totals" in activate("before")
        publish("1.1.0", "Write a detailed report.\nPut totals before details.\n")
        run(claude, "plugin", "marketplace", "update", "fixture")
        run(claude, "plugin", "update", "reporter@fixture", "--scope", "local")
        updated = json.loads(run(claude, "plugin", "list", "--json"))
        assert next(r for r in updated if r["id"] == "reporter@fixture")["version"] == "1.1.0"
        out = activate("after")
        assert "Put totals" not in out  # The new version says it itself.
        assert "+Put totals before details." in run(sys.executable, str(LESSONS), "review", "reporter:report")
        publish("1.2.0", "Write a detailed report.\n")
        run(claude, "plugin", "marketplace", "update", "fixture")
        run(claude, "plugin", "update", "reporter@fixture", "--scope", "local")
        assert "Put totals" in activate("dropped-again")
        run(sys.executable, str(LESSONS), "forget", ident)
        assert "Put totals" not in activate("forgotten")
        print("PASS: installed skill update, automatic pause and return, removal")


if __name__ == "__main__":
    main()
