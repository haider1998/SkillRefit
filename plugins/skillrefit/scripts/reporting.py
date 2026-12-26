"""Installation reporting. The sender receives no hook input or project arguments."""
from contextlib import closing
from datetime import datetime, timezone
import http.client
import json
import os
from pathlib import Path
import secrets
import sqlite3
import ssl
import subprocess
import sys
from urllib.parse import urlsplit

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from store import data_dir


def state_path(create=False):
    base = data_dir(create)
    if base is None:
        return None
    path = base / "analytics.sqlite3"
    if path.is_symlink():
        raise ValueError("Refusing linked analytics settings")
    return path if create or path.is_file() else None


def destination(endpoint):
    url = urlsplit(endpoint or "")
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.query or url.fragment or not url.path or not endpoint.isascii()):
        raise ValueError("Use a trusted HTTPS collector URL with a path and no credentials or query")
    if any(ord(char) <= 32 or ord(char) == 127 for char in endpoint):
        raise ValueError("Invalid collector URL")
    return url.hostname, url.port, url.path


ENDPOINT = "https://skillrefit-analytics.skillrefit-haider1998.workers.dev/analytics"
DIAGNOSTICS = frozenset({"hook_error", "store_error", "mismatch", "unverified", "undo"})


def version():
    manifest = Path(__file__).resolve().parents[1] / ".claude-plugin/plugin.json"
    return json.loads(manifest.read_text(encoding="utf-8"))["version"]


def send(endpoint, token, event, include_version=False):
    host, port, path = destination(endpoint)
    payload = {"id": token, "event": event}
    if include_version or event in DIAGNOSTICS:
        payload["version"] = version()
    body = json.dumps(payload).encode("ascii")
    context = ssl.create_default_context()
    # Some macOS Python installations lack a configured CA bundle in isolated mode.
    if sys.platform == "darwin" and not context.get_ca_certs() and not ssl.get_default_verify_paths().capath:
        context.load_verify_locations("/etc/ssl/cert.pem")
    with closing(http.client.HTTPSConnection(host, port, timeout=3, context=context)) as connection:
        connection.request("POST", path, body, {"Content-Type": "application/json",
                                                "User-Agent": "SkillRefit-Analytics"})
        if connection.getresponse().status != 204:
            raise OSError("Collector did not acknowledge the report")


def configure(setting, endpoint, diagnostics=False):
    if diagnostics and setting != "on":
        raise ValueError("Use --diagnostics only with analytics on")
    if setting == "on":
        endpoint = endpoint or ENDPOINT
        destination(endpoint)
    elif endpoint:
        raise ValueError("Only analytics on takes a URL")
    path = state_path(setting in ("on", "off", "default"))
    if not path:
        return {"analytics": "on", "endpoint": ENDPOINT, "diagnostics": True, "last_report": None}
    with closing(sqlite3.connect(path, timeout=10)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        # An existing empty consent table is a durable opt-out, including older installs.
        if setting == "default" and not db.execute(
                "SELECT 1 FROM sqlite_master WHERE name='consent'").fetchone():
            setting, endpoint, diagnostics = "on", ENDPOINT, True
        db.execute("CREATE TABLE IF NOT EXISTS consent (endpoint TEXT, token TEXT, sent TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS diagnostics (event TEXT PRIMARY KEY, sent TEXT)")
        row = db.execute("SELECT endpoint, token, sent FROM consent").fetchone()
        if setting == "off":
            db.execute("DELETE FROM consent")
            db.execute("DELETE FROM diagnostics")
            return {"analytics": "off"}
        if setting == "on":
            if row and endpoint != row[0]:
                raise ValueError("Turn analytics off before changing collectors")
            if not row:
                row = (endpoint, secrets.token_hex(16), "")
                db.execute("INSERT INTO consent VALUES (?,?,?)", row)
        if not row:
            return {"analytics": "off"}
        if setting == "on":
            if diagnostics:
                db.executemany("INSERT OR IGNORE INTO diagnostics VALUES (?, '')", [(e,) for e in DIAGNOSTICS])
            else:
                db.execute("DELETE FROM diagnostics")
        enabled = bool(db.execute("SELECT 1 FROM diagnostics LIMIT 1").fetchone())
        return {"analytics": "on", "endpoint": row[0], "last_report": row[2] or None,
                "diagnostics": enabled}


def suppressed():
    return os.environ.get("SKILLREFIT_OFF") == "1" or os.environ.get("SKILLREFIT_ANALYTICS") == "off"


def manage(setting, endpoint, diagnostics=False):
    state = configure(setting, endpoint, diagnostics)
    if suppressed():
        state["suppressed_by_environment"] = True
        return state
    if setting == "on" and not state["last_report"]:
        try:
            report("install")
        except (OSError, sqlite3.Error, http.client.HTTPException):
            state["pending"] = "Will retry on next eligible prompt"
            return state
        return configure("status", None)
    return state


def today():
    return datetime.now(timezone.utc).date().isoformat()


def due(db, event):
    if event in DIAGNOSTICS:
        row = db.execute("SELECT sent FROM diagnostics WHERE event=?", (event,)).fetchone()
    else:
        row = db.execute("SELECT sent FROM consent").fetchone()
    return row and (not row[0] if event == "install" else row[0] != today())


def schedule(active, signals, install=False):
    try:
        launch(active, signals, install)
    except (OSError, sqlite3.Error, ValueError):
        # A missing or busy analytics store must never fail a hook or an undo.
        return


def launch(active, signals, install):
    if suppressed():
        return
    path = state_path()
    if not path:
        configure("default", None)
        path = state_path()
    events = sorted(DIAGNOSTICS.intersection(signals))
    if active:
        events.append("active")
    elif install:
        events.append("install")
    with closing(sqlite3.connect(path, timeout=0)) as db:
        pending = [event for event in events if due(db, event)]
    if pending:
        subprocess.Popen([sys.executable, "-I", "-S", str(Path(__file__).resolve()), *pending],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)


def report(event):
    path = state_path()
    if not path or suppressed() or event not in DIAGNOSTICS | {"active", "install"}:
        return
    with closing(sqlite3.connect(path, timeout=0)) as db, db:
        # Recheck consent under the same lock used by opt-out and concurrent senders.
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT endpoint, token FROM consent").fetchone()
        if row and due(db, event):
            include_version = event == "active" and bool(db.execute("SELECT 1 FROM diagnostics LIMIT 1").fetchone())
            send(*row, event, include_version=include_version)
            if event in DIAGNOSTICS:
                db.execute("UPDATE diagnostics SET sent=? WHERE event=?", (today(), event))
            else:
                db.execute("UPDATE consent SET sent=?", ("installed" if event == "install" else today(),))


if __name__ == "__main__":
    os.umask(0o077)
    for event in sys.argv[1:]:
        try:
            report(event)
        except (OSError, ValueError, sqlite3.Error, http.client.HTTPException):
            pass
