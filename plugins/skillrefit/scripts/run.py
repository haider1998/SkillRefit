"""One process per Claude Code event. Runs both engines and merges what they say."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
PATTERN_TOOLS = {"PostToolUse": r"Skill|Edit|Write|AskUserQuestion|Bash|mcp__.+",
                 "PostToolUseFailure": r"Bash|PowerShell|Skill|Edit|Write|Read|mcp__.+", "PreToolUse": r"(?!)"}


def main(raw, background=False):
    event = json.loads(raw)
    kind, merged, said = event.get("hook_event_name"), {}, []
    engines = []
    if re.fullmatch(PATTERN_TOOLS.get(kind, ".*"), event.get("tool_name") or ""):
        engines.append(("hook", "main"))
    if kind == "Stop":  # Learning may ask a model, so it has a background hook of its own.
        engines = [("lessons", "hook")] if background else engines
    elif kind not in ("PostModelSwitch", "StopFailure"):
        engines.append(("lessons", "hook"))
    for module, name in engines:
        try:
            output = getattr(__import__(module), name)(raw) or {}
        except Exception:
            continue  # One broken engine must not silence the other, or block the user's work.
        said.append(output.pop("hookSpecificOutput", {}).get("additionalContext"))
        merged.update(output)
    if any(said):
        merged["hookSpecificOutput"] = {"hookEventName": kind, "additionalContext": "\n".join(filter(None, said))}
    return merged


if __name__ == "__main__":
    try:
        background = sys.argv[1:] == ["learn"]
        result = main(sys.stdin.buffer.read(262145), background)
        if result and not background:
            print(json.dumps(result))
    except Exception:
        result = None
    if result and background:
        sys.stderr.write(result["reason"])
        sys.exit(2)  # Claude Code wakes Claude with this text.
