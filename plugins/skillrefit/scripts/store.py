"""Local per-project ledger. No transcript, command, file content or prompt storage."""
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import time

SCHEMA = """
CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE rules(name TEXT PRIMARY KEY, state TEXT, source TEXT, reason TEXT,
                   uses INTEGER DEFAULT 0, revision INTEGER DEFAULT 0);
CREATE TABLE history(id INTEGER PRIMARY KEY, name TEXT, previous TEXT, reason TEXT, ts INTEGER);
CREATE TABLE evidence(name TEXT, kind TEXT, session TEXT, artifact TEXT, ts INTEGER,
                      PRIMARY KEY(name,kind,session), UNIQUE(name,kind,artifact));
CREATE TABLE sessions(id TEXT PRIMARY KEY, body TEXT, ts INTEGER);
CREATE TABLE links(name TEXT, skill TEXT, PRIMARY KEY(name,skill));
CREATE TABLE seen(id TEXT PRIMARY KEY, ts INTEGER);
CREATE TABLE checks(name TEXT, config TEXT, verdict TEXT, PRIMARY KEY(name,config));
CREATE TABLE recovery(kind TEXT, session TEXT, ts INTEGER, PRIMARY KEY(kind,session));
PRAGMA user_version=1;
"""

STOP = set("""a an and are as at be but by can do does for from have i if in into is it its me my
next of on or our please should so that the their them then there these this to use using
want we when whenever will with you your always remember time going forward now create
make build add get set run need also work same file project repo new all any""".split())


def words(text):
    out, seen = [], set()
    for match in re.finditer(r"[^\W\d_]\w{2,}", text.lower()):
        w = match[0]
        if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        if w not in STOP and w not in seen:
            seen.add(w)
            out.append(w)
            if len(out) == 40:
                break
    return out


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()[:32]


def key(path):
    stat = path.stat()
    return digest(f"{path}:{stat.st_dev}:{stat.st_ino}")


def data_dir(create=False):
    default = Path.home() / ".local/share/skillrefit"
    if os.name == "nt" and not os.environ.get("SKILLREFIT_HOME"):
        default = Path(os.environ["LOCALAPPDATA"]) / "SkillRefit"
    base = Path(os.environ.get("SKILLREFIT_HOME") or default)
    if not base.is_absolute() or base.is_symlink():
        raise ValueError("Choose a private absolute data directory")
    if create:
        base.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not base.is_dir():
        return None
    info = base.stat()
    # Windows inherits the profile directory ACL. POSIX mode bits cannot describe it.
    if os.name == "nt":
        if info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Choose a direct private data directory")
    elif info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("Data directory must be private (chmod 700)")
    return base


def locate(cwd, create=False, exact=False):
    """Never let an enclosing opt-in cover a nested repository."""
    base = data_dir(create)
    if base is None:
        return None
    for root in (cwd, *cwd.parents):
        db = base / (key(root) + ".sqlite3")
        if db.is_symlink():
            raise ValueError("Refusing linked database")
        if db.is_file() or create:
            return root, db
        if exact or (root / ".git").exists():
            break
    return None


class Store:
    def __init__(self, root, path, create=False):
        self.root = root
        self.diagnostics = set()
        self.now = int(time.time())
        # Avoid pathlib.as_uri(), which imports the HTTP client on newer Python.
        if not create and not path.is_file():
            raise ValueError("Project is not enabled")
        self.db = sqlite3.connect(str(path), timeout=0.012, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.sql = self.db.execute
        self.sql("PRAGMA trusted_schema=OFF")
        self.sql("PRAGMA max_page_count=4096")
        version = self.sql("PRAGMA user_version").fetchone()[0]
        if not version and create:
            self.db.executescript("BEGIN IMMEDIATE;" + SCHEMA + "COMMIT;")
        elif version != 1:
            raise ValueError("Unsupported database version")
        self.sql("BEGIN IMMEDIATE")

    def metric(self, key, increment=1):
        self.sql("""INSERT INTO meta(k,v) VALUES(?,?)
                    ON CONFLICT(k) DO UPDATE SET v=CAST(v AS INTEGER)+excluded.v""",
                 ("metric:" + key, increment))

    def get(self, k, default=""):
        row = self.sql("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
        return row[0] if row else default

    def set(self, k, v):
        self.sql("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, v))

    def session(self, sid):
        row = self.sql("SELECT body FROM sessions WHERE id=?", (sid,)).fetchone()
        return json.loads(row[0]) if row else {}

    def save(self, sid, data):
        self.sql("INSERT OR REPLACE INTO sessions VALUES(?,?,?)",
                 (sid, json.dumps(data), self.now))

    def rule(self, name):
        return self.sql("SELECT * FROM rules WHERE name=?", (name,)).fetchone()

    def change(self, name, state, reason, source="learned"):
        if state == "held":
            signal = {"two mismatching structured outcomes": "mismatch",
                      "trial missing verification": "unverified",
                      "undone by user": "undo"}.get(reason)
            if signal:
                self.diagnostics.add(signal)
        old = self.rule(name)
        self.sql("INSERT INTO history(name,previous,reason,ts) VALUES(?,?,?,?)",
                 (name, json.dumps(dict(old)) if old else None, reason, self.now))
        self.sql("""INSERT INTO rules(name,state,source,reason,revision) VALUES(?,?,?,?,1)
                    ON CONFLICT(name) DO UPDATE SET state=excluded.state,source=excluded.source,
                    reason=excluded.reason,uses=0,revision=revision+1""",
                 (name, state, source, reason))
        self.sql("DELETE FROM checks WHERE name=?", (name,))

    def vote(self, name, kind, sid, artifact):
        self.sql("INSERT OR IGNORE INTO evidence VALUES(?,?,?,?,?)",
                 (name, kind, sid, artifact, self.now))
        return self.count(name, kind)

    def count(self, name, kind):
        return self.sql("SELECT count(*) FROM evidence WHERE name=? AND kind=?",
                        (name, kind)).fetchone()[0]

    def forget(self, name):
        self.sql("DELETE FROM meta WHERE k=?", ("location:" + name,))
        self.sql("DELETE FROM meta WHERE k=?", ("shape:" + name,))
        for table in ("history", "rules", "checks", "links", "evidence"):
            self.sql(f"DELETE FROM {table} WHERE name=?", (name,))
        self.sql("DELETE FROM sessions")

    def prune(self):
        for table, days in (("sessions", 7), ("seen", 7), ("recovery", 30),
                            ("history", 90), ("evidence", 30)):
            self.sql(f"DELETE FROM {table} WHERE ts < ?", (self.now - days * 86400,))
        self.sql("DELETE FROM seen WHERE rowid NOT IN (SELECT rowid FROM seen ORDER BY rowid DESC LIMIT 5000)")
        self.sql("DELETE FROM history WHERE id NOT IN (SELECT id FROM history ORDER BY id DESC LIMIT 500)")
        for row in self.sql("""SELECT name FROM rules WHERE ((state='candidate' AND name LIKE 'pattern-%')
                                 OR (source='learned' AND name LIKE 'repair-%' AND state!='held'))
                               AND NOT EXISTS (SELECT 1 FROM evidence WHERE evidence.name=rules.name AND kind='support')""").fetchall():
            self.forget(row[0])
        self.set("cleaned", str(self.now))
