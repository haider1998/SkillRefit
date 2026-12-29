"""Observe skill-specific lesson delivery through an upgrade, a rollback and a second project.

Uses the offline test fixture, local temporary skill files and real CLI/hook subprocesses.
No model calls. Measures hook output, not generated reports.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from test_skill_updates import BODY, SkillUpdates

RULE = "Put totals before details."


def run():
    fixture = SkillUpdates()
    try:
        fixture.setUp()
        fixture.env["SKILLREFIT_ANALYTICS"] = "off"
        paths = {}
        for name, project in (("A", fixture.a), ("B", fixture.b)):
            path = project / ".claude/skills/report/SKILL.md"
            path.parent.mkdir(parents=True)
            path.write_text(BODY, encoding="utf-8")
            paths[name] = path

        def observe(name, step):
            out = fixture.hook(fixture.a if name == "A" else fixture.b, step,
                               "PreToolUse", tool_name="Skill", tool_input={"skill": "report"})
            print(f"{name} {step:22} reminder={RULE in out} review={'was updated' in out}")
            return out

        ident = fixture.cli("add", RULE, "--skill", "report").split()[1]
        for name in paths:
            if RULE not in observe(name, "original"):
                raise RuntimeError("Missing initial lesson")
        paths["A"].write_text(BODY + RULE + "\n", encoding="utf-8")
        observe("A", "adds-rule")
        fixture.cli("review-result", ident, "covered", cwd=fixture.a)
        observe("A", "marked-covered")
        observe("B", "unchanged")
        paths["A"].write_text(BODY, encoding="utf-8")
        observe("A", "rollback")
        fixture.cli("approve", ident, cwd=fixture.a)
        observe("A", "manual-restore")
    finally:
        fixture.doCleanups()


if __name__ == "__main__":
    run()
