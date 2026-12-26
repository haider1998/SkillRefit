"""SkillRefit collector. Expose only the POST route through an HTTPS proxy."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from wsgiref.simple_server import WSGIRequestHandler, make_server


DIAGNOSTICS = {"hook_error", "store_error", "mismatch", "unverified", "undo"}


def record(db, payload):
    if (not isinstance(payload, dict) or not isinstance(payload.get("id"), str)
            or not re.fullmatch("[0-9a-f]{32}", payload["id"])
            or not isinstance(payload.get("event"), str)):
        raise ValueError("Invalid report")
    event = payload["event"]
    if event in DIAGNOSTICS or (event == "active" and "version" in payload):
        if (payload.keys() != {"id", "event", "version"} or not isinstance(payload["version"], str)
                or not re.fullmatch("[0-9][a-zA-Z0-9.-]{0,31}", payload["version"])):
            raise ValueError("Invalid diagnostic")
    elif event not in ("install", "active") or payload.keys() != {"id", "event"}:
        raise ValueError("Invalid report")
    identifier = hashlib.sha256(payload["id"].encode("ascii")).digest()
    with db:
        db.execute("INSERT OR IGNORE INTO installs VALUES (?, date('now'))", (identifier,))
        if event == "active":
            db.execute("INSERT OR IGNORE INTO activity VALUES (?, date('now'), ?)", (identifier, payload.get("version")))
        elif event in DIAGNOSTICS:
            db.execute("INSERT OR IGNORE INTO diagnostics VALUES (?, date('now'), ?, ?)",
                       (identifier, event, payload["version"]))
        db.execute("DELETE FROM activity WHERE day < date('now', '-29 days')")
        db.execute("DELETE FROM diagnostics WHERE day < date('now', '-29 days')")


def collector(path):
    def app(env, start_response):
        status = "404 Not Found"
        if env["REQUEST_METHOD"] == "POST" and env["PATH_INFO"] == "/analytics":
            try:
                size = int(env.get("CONTENT_LENGTH") or 0)
                if not 0 < size <= 128 or env.get("CONTENT_TYPE") != "application/json":
                    raise ValueError("Invalid request")
                payload = json.loads(env["wsgi.input"].read(size).decode("ascii"))
                with closing(sqlite3.connect(path)) as db:
                    record(db, payload)
                status = "204 No Content"
            except (ValueError, RecursionError):
                status = "400 Bad Request"
            except sqlite3.Error:
                status = "503 Service Unavailable"
        start_response(status, [])
        return []
    return app


class QuietHandler(WSGIRequestHandler):
    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["serve", "stats"])
    parser.add_argument("database", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    with closing(sqlite3.connect(args.database)) as db:
        columns = {row[1] for row in db.execute("PRAGMA table_info(activity)")}
        if columns and "version" not in columns:
            db.execute("ALTER TABLE activity ADD COLUMN version TEXT")
        db.executescript(Path(__file__).with_name("cloudflare").joinpath("schema.sql").read_text())
        if args.command == "stats":
            db.row_factory = sqlite3.Row
            result = dict(db.execute("SELECT * FROM usage_stats").fetchone())
            result["diagnostics"] = [dict(row) for row in db.execute("SELECT * FROM diagnostic_stats")]
            result["releases"] = [dict(row) for row in db.execute("SELECT * FROM release_stats")]
            print(json.dumps(result, indent=2))
            return
    with make_server("127.0.0.1", 8765, collector(args.database), handler_class=QuietHandler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
