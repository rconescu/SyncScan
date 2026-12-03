"""Transactional application state, independent of a Codex session."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import uuid


def now():
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.root.chmod(0o700)
        self.db = sqlite3.connect(self.root / "manager.sqlite3", timeout=30)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("PRAGMA wal_autocheckpoint=64")
        self.db.execute("PRAGMA journal_size_limit=1048576")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS profiles(id TEXT PRIMARY KEY, name TEXT NOT NULL, model TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS preparations(id TEXT PRIMARY KEY, profile TEXT NOT NULL, package TEXT NOT NULL,
          device TEXT NOT NULL, fingerprint TEXT NOT NULL, state TEXT NOT NULL, created TEXT NOT NULL, detail TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS imports(id TEXT PRIMARY KEY, collection TEXT NOT NULL, profile TEXT,
          state TEXT NOT NULL, created TEXT NOT NULL, report TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY, created TEXT NOT NULL, title TEXT NOT NULL, detail TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS plans(id TEXT PRIMARY KEY, created REAL NOT NULL, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reviews(id TEXT PRIMARY KEY, created TEXT NOT NULL, reason TEXT NOT NULL, path TEXT NOT NULL);
        """)
        if not self.db.execute("SELECT 1 FROM profiles").fetchone():
            for name, model in (("My F-150", "2016 Ford F-150"), ("Explorer Sport", "2017 Ford Explorer Sport")):
                self.db.execute("INSERT INTO profiles VALUES(?,?,?)", (str(uuid.uuid4()), name, model))
        self.db.commit()

    def close(self):
        self.db.close()

    def __del__(self):
        if hasattr(self, "db"):
            self.db.close()

    def setting(self, key, default=None):
        row = self.db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set_setting(self, key, value):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (key, json.dumps(value)))

    def event(self, title, detail=""):
        with self.db:
            self.db.execute("INSERT INTO activity(created,title,detail) VALUES(?,?,?)", (now(), title[:256], detail[:4096]))
            self.db.execute("DELETE FROM activity WHERE id NOT IN (SELECT id FROM activity ORDER BY id DESC LIMIT 4096)")

    def rows(self, table, limit=100):
        if table not in ("profiles", "imports", "preparations", "activity", "reviews"):
            raise ValueError("Unknown store table")
        order = "rowid DESC" if table != "profiles" else "rowid"
        return [dict(row) for row in self.db.execute(f"SELECT * FROM {table} ORDER BY {order} LIMIT ?", (limit,))]

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield self.db
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
