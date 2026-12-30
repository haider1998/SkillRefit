"""Shared, human-editable examples for the docs and offline checks."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
URL = "https://haider1998.github.io/SkillRefit/"
REPO = "https://github.com/haider1998/SkillRefit"
RAW = "https://raw.githubusercontent.com/haider1998/SkillRefit/main/"
PLUGIN_LIST = URL + "marketplace.json"
INSTALL = "claude plugin install skillrefit --marketplace " + PLUGIN_LIST
VERSION = json.loads((ROOT / "plugins/skillrefit/.claude-plugin/plugin.json").read_text())["version"]


def recipes():
    for row in json.loads((ROOT / "docs/skills.json").read_text(encoding="utf-8")):
        labels, values = row["labels"], row["example"]
        kind = row.get("format", "Markdown headings")
        if kind == "CSV columns":
            reply = ",".join(labels) + "\n" + ",".join(values)
        elif kind == "JSON keys":
            reply = json.dumps(dict(zip(labels, values, strict=True)), indent=2)
        else:
            reply = "\n".join(f"## {k}\n{v}" for k, v in zip(labels, values, strict=True))
        yield dict(row, reply=reply, source="https://github.com/anthropics/skills/tree/main/skills/" + row["skill"],
                   prompt=f"For {row['topic']} use {kind} {', '.join(labels)}.",
                   exception=row["query"].rstrip(".") + " as plain text this time.")
