"""Pattern engine hook. A broken or busy store must not block normal work."""
import json
import os
import sys

LIMIT = 262144


def report_if_configured(base, active, signals):
    # Reporting is opt-in. Most hooks need no reporting module, HTTP/TLS imports,
    # or subprocess machinery at all. Keep the sender's independent consent check.
    if os.environ.get("SKILLREFIT_ANALYTICS") == "off" or not (base / "analytics.sqlite3").is_file():
        return
    from reporting import schedule
    schedule(active, signals)


def main(raw):
    os.umask(0o077)
    if len(raw) > LIMIT:
        return
    event = json.loads(raw)
    failure = event.get("hook_event_name") == "PostToolUseFailure"
    if (not event.get("session_id") or not event.get("cwd")
            or (event.get("agent_id") and not failure) or os.environ.get("SKILLREFIT_OFF") == "1"):
        return
    curl = False
    if not failure and event.get("tool_name") == "Bash":
        command = event.get("tool_input", {}).get("command", "")
        curl = command.startswith("curl -")
        if not curl and command not in ("npm test", "pnpm test", "python3 -m unittest", "pytest"):
            return
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from store import locate, Store
    cwd = Path(event["cwd"])
    if not cwd.is_absolute():
        return
    target = locate(cwd.resolve(strict=True))
    if not target:
        return
    from contextlib import closing
    import sqlite3
    try:
        from engine import process
        store = Store(*target)
        with closing(store.db), store.db:
            if (curl or event.get("tool_name", "").startswith("mcp__")) and not store.get("profile"):
                return
            result = process(store, event)
            active = (event.get("hook_event_name") == "UserPromptSubmit" and not event.get("is_meta")
                      and event.get("origin") not in ("scheduled", "agent", "task", "system")
                      and store.get("mode") and not store.get("paused"))
    except Exception as error:
        report_if_configured(target[1].parent, False, {"store_error" if isinstance(error, sqlite3.Error) else "hook_error"})
        return
    if active or store.diagnostics:
        report_if_configured(target[1].parent, active, store.diagnostics)
    return result


if __name__ == "__main__":
    try:
        output = main(sys.stdin.buffer.read(LIMIT + 1))
        if output:
            print(json.dumps(output))
    except Exception:
        # No event content, tracebacks or file names go back into Claude.
        pass
