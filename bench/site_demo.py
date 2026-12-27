"""Verify the website's example prompts against local hooks with synthetic events."""
import json
from pathlib import Path
import sys
import tempfile

from scenarios import Project, ROOT

OUTPUT = ROOT / "site/demo.json"


def workflows(root):
    source, target = [Project(root, name, "--adaptive") for name in ("storefront", "billing")]
    for project in (source, target):
        project.cli("profile", "join", "studio")
    skill = dict(tool_name="Skill", tool_input={"skill": "public:frontend-design"})
    source.event("a", "UserPromptSubmit", prompt="Build a checkout page.")
    source.event("a", "PostToolUse", **skill)
    source.event("a", "Stop")
    source.event("a", "UserPromptSubmit", prompt="From now on, start in Figma before coding.")
    source.event("a", "Stop")
    figma = []
    for sid, prompt, name in [
        ("pricing", "Build a pricing page.", "public:frontend-design"),
        ("skip", "Build a pricing page without Figma.", "public:frontend-design"),
        ("other", "Build a pricing page.", "other:design"),
    ]:
        before = target.event(sid, "UserPromptSubmit", prompt=prompt)
        hint = target.event(sid, "PostToolUse", tool_name="Skill", tool_input={"skill": name})
        if before or ("Figma" in hint) != (sid == "pricing") or (sid != "pricing" and hint):
            raise AssertionError((sid, before, hint))
        figma.append(dict(prompt=prompt, skill=name.split(":")[1], hint=hint))

    source.event("b", "UserPromptSubmit", prompt="Contact an external service.")
    url = "https://example.org/status"
    source.event("b", "PostToolUseFailure", tool_name="Bash", error="Exit code 7",
                 tool_input={"command": "curl -fsS " + url})
    source.event("b", "PostToolUse", tool_name="Bash", tool_response={"stdout": "OK"},
                 tool_input={"command": 'curl -fsS --proxy "$CORP_PROXY" ' + url})
    source.event("b", "Stop")
    proxy = []
    for sid, prompt in [("external", "Call another external API."),
                        ("direct", "Call an external API without a proxy."),
                        ("internal", "Call an internal service.")]:
        hint = target.event(sid, "UserPromptSubmit", prompt=prompt)
        if ("approved proxy" in hint) != (sid == "external") or (sid != "external" and hint):
            raise AssertionError((sid, hint))
        proxy.append(dict(prompt=prompt, skill="Billing", hint=hint))
    return dict(figma=figma, proxy=proxy)


def design(root):
    project = Project(root, "design", "--adaptive")
    skill = dict(tool_name="Skill", tool_input={"skill": "pilot:frontend-design"})
    project.event("first", "UserPromptSubmit",
                  prompt="For checkout screens use BrandButton instead of Button.")
    project.event("first", "PostToolUse", **skill)
    target = project.path / "Payment.tsx"
    target.write_text("<BrandButton>Pay</BrandButton>", encoding="utf-8")
    project.event("first", "PostToolUse", tool_name="Edit",
                  tool_input=dict(file_path=str(target), old_string="<Button>Pay</Button>",
                                  new_string=target.read_text(encoding="utf-8")))
    project.event("first", "Stop")
    cases = []
    for sid, message in [
        ("recall", "Build the checkout confirmation screen."),
        ("override", "Build the checkout confirmation screen using Button."),
        ("other", "Build the checkout confirmation screen."),
    ]:
        project.event(sid, "SessionStart")
        before = project.event(sid, "UserPromptSubmit", prompt=message)
        active = skill if sid != "other" else dict(tool_name="Skill", tool_input={"skill": "pilot:doc-coauthoring"})
        hint = project.event(sid, "PreToolUse", **active)
        if before or (("BrandButton" in hint) != (sid == "recall")) or (sid != "recall" and hint):
            raise AssertionError((sid, before, hint))
        cases.append(dict(prompt=message, skill=active["tool_input"]["skill"].split(":")[1], hint=hint))
    return cases


def tests(root):
    project = Project(root, "app", "--adaptive")
    (project.path / "package.json").write_text('{"packageManager":"pnpm@10.0.0"}', encoding="utf-8")
    project.event("first", "UserPromptSubmit", prompt="Check the latest fix.")
    project.event("first", "PostToolUseFailure", tool_name="Bash", error="Exit code 1",
                  tool_input={"command": "npm test"})
    project.event("first", "PostToolUse", tool_name="Bash", tool_input={"command": "pnpm test"})
    project.event("first", "Stop")
    cases = []
    for sid, message in [("recall", "Run the tests"), ("override", "Run npm test"),
                         ("other", "Draft a release summary")]:
        project.event(sid, "SessionStart")
        hint = project.event(sid, "UserPromptSubmit", prompt=message)
        if ("pnpm" in hint) != (sid == "recall") or (sid != "recall" and hint):
            raise AssertionError((sid, hint))
        cases.append(dict(prompt=message, skill="Project", hint=hint))
    return cases


def checkout(root):
    project = Project(root, "shop", "--adaptive", "--remember-paths")
    skill = dict(tool_name="Skill", tool_input={"skill": "pilot:frontend-design"})
    project.event("first", "UserPromptSubmit", prompt="Change the checkout button in checkout.html.")
    project.event("first", "PostToolUse", **skill)
    project.event("first", "PostToolUseFailure", tool_name="Read", error="File does not exist",
                  tool_input={"file_path": str(project.path / "checkout.html")})
    target = project.path / "ui/checkout.html"
    target.parent.mkdir()
    target.write_text("<button>Reserve</button>", encoding="utf-8")
    project.event("first", "PostToolUse", tool_name="Edit",
                  tool_input=dict(file_path=str(target), old_string="Pay", new_string="Reserve"))
    project.event("first", "Stop")
    cases = []
    for sid, message in [
        ("recall", "Change Reserve to Continue in checkout.html."),
        ("override", "Change Reserve to Continue in archive/checkout.html."),
        ("other", "Change Reserve to Continue in checkout.html."),
    ]:
        project.event(sid, "SessionStart")
        before = project.event(sid, "UserPromptSubmit", prompt=message)
        active = skill if sid != "other" else dict(tool_name="Skill", tool_input={"skill": "pilot:doc-coauthoring"})
        hint = project.event(sid, "PostToolUse", **active)
        if before or (("ui/checkout.html" in hint) != (sid == "recall")) or (sid != "recall" and hint):
            raise AssertionError((sid, before, hint))
        cases.append(dict(prompt=message, skill=active["tool_input"]["skill"].split(":")[1], hint=hint))
    return cases


def meetings(root):
    project = Project(root, "team", "--adaptive")
    project.teach("From now on, for meeting recaps use headings Decisions, Next Steps and Owners.",
                  ["## Decisions\nBlue\n## Next Steps\nOrder fabric\n## Owners\nMaya"])
    cases = []
    for sid, message in [
        ("recall", "Draft our meeting minutes."),
        ("override", "Draft our meeting minutes in plain text this time."),
        ("other", "Draft a launch announcement."),
    ]:
        project.event(sid, "SessionStart")
        hint = project.event(sid, "UserPromptSubmit", prompt=message)
        if ("Owners" in hint) != (sid == "recall") or (sid != "recall" and hint):
            raise AssertionError((sid, hint))
        cases.append(dict(prompt=message, skill="internal-comms", hint=hint))
    return cases


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        data = dict(**workflows(root), design=design(root), tests=tests(root), checkout=checkout(root), notes=meetings(root))
    text = json.dumps(data, indent=2) + "\n"
    if sys.argv[1:] == ["--write"]:
        OUTPUT.write_text(text, encoding="utf-8", newline="\n")
    elif OUTPUT.read_text(encoding="utf-8") != text:
        raise SystemExit("Website demo differs from local hooks. Review changes and run with --write.")
    print("Verified eighteen website scenarios against local hooks.")


if __name__ == "__main__":
    main()
