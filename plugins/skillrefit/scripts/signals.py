"""Closed set of facts. Untrusted text never becomes a future instruction."""
import json
from pathlib import Path
import re

FACTS = {
    "grid": "Admin tables in this project use the existing DataGrid component.",
    "compact": "Admin tables in this project use compact density.",
    "brief": "The preferred completion report is brief, with up to three bullets.",
    "pnpm": "The project's package manager is pnpm.",
    "npm": "The project's package manager is npm.",
}
UI = {"grid", "compact"}
PM = {"pnpm", "npm"}
EXCLUDE = re.compile(r"\b(marketing|prototype|spacious|roomy|comfortable|normal density|accessibility|"
                     r"except|instead of compact|only today|just this|one[- ]off|this time|do not|don't|never|avoid|not|no)\b")
ADMIN = re.compile(r"\badmin(?:istration)?\b|/admin/")
TABLE = re.compile(r"\b(tables?|grid|datagrid|listings?)\b")
PACKAGE = re.compile(r"\b(install|dependencies|dependency|packages?|lockfile|node modules|run tests)\b")
VERB = re.compile(r"\b(use|switch to|prefer|make|change|replace|set|keep|please use)\b")
SKILL = re.compile(r"[a-zA-Z0-9_-]{1,64}:[a-zA-Z0-9_-]{1,64}")


def classify(prompt):
    """Return eligible scopes, possible corrections and any direct skill name."""
    if not isinstance(prompt, str) or len(prompt) > 1500 or any(
            marker in prompt for marker in ('\n', '<', '>', '`', '"', '[', ']', '://')):
        return set(), set(), ""
    p = prompt.lower().strip()
    if not p or p.startswith("/skillrefit:") or EXCLUDE.search(p):
        return set(), set(), ""
    command = p.split()[0][1:] if p.startswith("/") else ""
    if command and not SKILL.fullmatch(command):
        return set(), set(), ""
    eligible, wants = set(), set()
    if ADMIN.search(p) and TABLE.search(p):
        eligible.update(UI)
        if VERB.search(p):
            if re.search(r"\bdatagrid\b", p):
                wants.add("grid")
            if re.search(r"\bcompact\b", p):
                wants.add("compact")
    if PACKAGE.search(p):
        eligible.update(PM)
    managers = set(re.findall(r"\b(pnpm|npm|yarn|bun)\b", p))
    if managers:
        eligible.difference_update(PM)
        if len(managers) == 1 and VERB.search(p):
            wants.update(managers & PM)
    if not re.search(r"\b(detail\w*|explain|audit|thorough|long|full|comprehensive|step.by.step)\b", p):
        eligible.add("brief")
    if re.fullmatch(r"(?:please )?(?:always )?(?:keep|make) (?:the |your )?"
                    r"(?:final |completion )?(?:report|summary|answer|response)s? "
                    r"(?:brief|short|concise)[.!]?", p):
        wants.add("brief")
    return eligible, wants, command


def read_small(root, path):
    path = Path(path)
    if not path.is_absolute():
        path = root / path
    if ".." in path.parts or not path.is_relative_to(root) or path.resolve() != path:
        return None
    if not path.is_file() or path.stat().st_size > 131072:
        return None
    with path.open("rb") as f:
        content = f.read(131073)
    if len(content) <= 131072:
        return content.decode("utf8", errors="replace")
    return None


def ui_result(root, path):
    path = Path(path)
    if not path.is_absolute():
        path = root / path
    if (not path.is_relative_to(root) or path.suffix not in (".tsx", ".jsx")
            or "admin" not in path.relative_to(root).parts):
        return None
    body = read_small(root, path)
    if not body:
        return None
    # Intentional narrow syntax. Ambiguous JSX never counts as a positive check.
    body = re.sub(r"/\*.*?\*/|//[^\n]*", "", body, flags=re.S)
    imports = re.findall(r"""(?m)^\s*import\s+(?:DataGrid|\{\s*DataGrid\s*\})\s+from\s+['"]([^'"]+)['"]""", body)
    tags = re.findall(r"<DataGrid\b([^<>]*)>", body)
    if len(imports) != 1 or len(tags) != 1:
        return None
    compact = bool(re.search(r"""\bdensity\s*=\s*['"]compact['"]""", tags[0]))
    return imports[0], compact


def manager(root):
    data = read_small(root, "package.json")
    if not data:
        return ""
    try:
        value = json.loads(data)
    except ValueError:
        return ""
    if not isinstance(value, dict):
        return ""
    pm = str(value.get("packageManager", "")).split("@")[0]
    locks = [name for name, file in (("npm", "package-lock.json"), ("pnpm", "pnpm-lock.yaml"),
                                     ("yarn", "yarn.lock"), ("bun", "bun.lock"))
             if (root / file).exists()]
    return pm if pm in PM and (not locks or locks == [pm]) else ""


def test_kind(command):
    if not isinstance(command, str):
        return ""
    return {"npm test": "npm-test", "pnpm test": "pnpm-test",
            "python3 -m unittest": "unittest", "pytest": "pytest"}.get(command.strip(), "")
