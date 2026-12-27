"""Claude Code command hook. A broken or busy store must not block normal work."""
import json
import os
import sys

LIMIT = 262144


def main():
    os.umask(0o077)
    raw = sys.stdin.buffer.read(LIMIT + 1)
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
        from reporting import schedule
        schedule(False, {"store_error" if isinstance(error, sqlite3.Error) else "hook_error"})
        return
    if result:
        print(json.dumps(result))
    if active or store.diagnostics:
        from reporting import schedule
        schedule(active, store.diagnostics)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # No event content, tracebacks or file names go back into Claude.
        pass
