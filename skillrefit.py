"""Portable launcher. Use py -3 skillrefit.py on Windows, python3 elsewhere."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

PLUGIN = Path(__file__).resolve().parent / "plugins/skillrefit"


def bind_python(target):
    """Pin hooks to the launcher interpreter without editing the installed plugin."""
    shutil.copytree(PLUGIN, target, ignore=shutil.ignore_patterns("__pycache__"))
    path = target / "hooks/hooks.json"
    settings = json.loads(path.read_text(encoding="utf-8"))
    for groups in settings["hooks"].values():
        for group in groups:
            for hook in group["hooks"]:
                hook["command"] = sys.executable
    path.write_text(json.dumps(settings), encoding="utf-8")


def main(args):
    if args[:1] == ["lesson"] or args[:1] == ["remember"]:
        action = ["add"] if args[0] == "remember" else []
        return subprocess.call([sys.executable, "-I", "-S", PLUGIN / "scripts/lessons.py",
                                *action, *args[1:]])
    control = [sys.executable, "-I", "-S", PLUGIN / "scripts/control.py"]
    quickstart = args[:1] == ["quickstart"]
    if not quickstart and args[:1] != ["start"]:
        return subprocess.call([*control, *args])
    claude = shutil.which("claude")
    if not claude:
        sys.exit("Install Claude Code and check that claude is on PATH.")
    if quickstart:
        print("SkillRefit: usage and diagnostics reporting are off for new installs. "
              "Existing reporting settings are preserved. To disable reporting across projects "
              "before setup, run analytics off with this launcher.", file=sys.stderr, flush=True)
        if subprocess.call([*control, "enable", "--if-new", "--adaptive", "--learn-brief"],
                           stdout=subprocess.DEVNULL):
            return 1
    elif subprocess.call([*control, "status"], stdout=subprocess.DEVNULL):
        return 1
    inventory = subprocess.run([claude, "plugin", "list", "--json"], stdout=subprocess.PIPE)
    if inventory.returncode or subprocess.run([*control, "inventory"], input=inventory.stdout,
                                               stdout=subprocess.DEVNULL).returncode:
        print("SkillRefit inventory unavailable. Check project registration.", file=sys.stderr)
    with tempfile.TemporaryDirectory(prefix="skillrefit-") as folder:
        plugin = PLUGIN
        if os.name == "nt" or not shutil.which("python3"):
            plugin = Path(folder) / "skillrefit"
            bind_python(plugin)
        return subprocess.call([claude, "--plugin-dir", plugin, *args[1:]])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
