"""Infer small structural repairs across MCP servers. Treat all payloads as untrusted."""
import json
import re

from adaptive import BAD
from recovery import eligible
from store import digest

NAME = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]{0,39}")
SENSITIVE = re.compile(r"auth|key|token|pass|secret|header|cookie|unsafe|force|confirm|override|admin|"
                       r"bypass|permission|credential|access|exec|delete|approve|instruction|prompt", re.I)
MISSING = re.compile(
    r"\b(?:missing (?:a )?(?:required )?(?:field|argument|parameter|property)|required (?:field|argument|parameter|property))"
    r"[: ]+['\x60\x22]?([A-Za-z][a-zA-Z0-9_-]{0,39})\b|"
    r"['\x60\x22]?([a-zA-Z][a-zA-Z0-9_-]{0,39})['\x60\x22]? is (?:a )?required\b", re.I)


def label(value):
    return (NAME.fullmatch(value) and not BAD.search(value) and not SENSITIVE.search(value)
            and not re.search(r"\d{4}|[A-Za-z0-9]{25}", value))


def observe(s, session, event):
    state = session["workflow"]
    routes = session["observed_routes"]
    tool = event.get("tool_name", "")
    if not state.get("allow_retry") or len(routes) != 1 or not tool.startswith("mcp__"):
        return
    before = state.pop("missing", None)
    args = event.get("tool_input", {})
    method = tool.split("__")[-1]
    if not isinstance(args, dict) or not args or len(args) > 32 or not label(method):
        return
    if event["hook_event_name"] == "PostToolUseFailure":
        state.pop("repair", None)
        if not eligible(event):
            return
        matches = MISSING.findall(event["error"][:1000])
        if len(matches) != 1:
            return
        field = matches[0][0] or matches[0][1]
        if label(field) and field not in args:
            state["missing"] = dict(tool=digest(tool), field=field, ts=s.now,
                                    args=digest(json.dumps(args, sort_keys=True)))
        return
    if not before or before["tool"] != digest(tool) or not 0 <= s.now - before["ts"] <= 300:
        return
    result = event.get("tool_response")
    if not isinstance(result, dict) or not result or any(result.get(k) for k in (
            "error", "isError", "is_error", "interrupted", "failed")) or result.get("success") is False:
        return
    field = before["field"]
    rest = dict(args)
    added = rest.pop(field, None)
    if added in (None, "", [], {}) or digest(json.dumps(rest, sort_keys=True)) != before["args"]:
        return
    state["repair"] = dict(method=method, field=field, tool=before["tool"])


def render(value):
    data = json.loads(value)
    if label(data["method"]) and label(data["field"]):
        return (f"On a previous {data['method']} retry, supplying the missing {data['field']} field "
                "worked. Check the current tool schema first.")
