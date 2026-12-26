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
    if not failure and event.get("tool_name") == "Bash" and event.get("tool_input", {}).get("command") not in (
            "npm test", "pnpm test", "python3 -m unittest", "pytest"):
        return
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from store import locate, Store
    cwd = Path(event["cwd"])
    if not cwd.is_absolute():
        return
    target = locate(cwd.resolve(strict=True))
    if target:
        from engine import process
        store = Store(*target)
        with store.db:
            result = process(store, event)
        store.db.close()
        if result:
            print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # No event content, tracebacks or file names go back into Claude.
        pass
