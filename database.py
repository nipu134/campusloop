"""SQLite persistence layer for CampusLoop."""
import os
import sqlite3
from contextlib import contextmanager

DEFAULT_DB_PATH = os.environ.get("CAMPUSLOOP_DB", "campusloop.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL CHECK (role IN ('student','teacher','researcher')),
    phone TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS equipment (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    total_qty INTEGER NOT NULL CHECK (total_qty > 0),
    available_qty INTEGER NOT NULL CHECK (available_qty >= 0)
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    equipment_id INTEGER NOT NULL REFERENCES equipment(id),
    borrowed_on TEXT NOT NULL,
    due_on TEXT NOT NULL,
    returned_on TEXT,
    fine REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    channel TEXT NOT NULL,
    message TEXT NOT NULL,
    created_on TEXT NOT NULL
);
"""


class Database:
    """Thin wrapper over sqlite3 so services never touch connections directly
    (this is also the seam that tests replace with a mock)."""

    def __init__(self, path=None):
        self.path = path or DEFAULT_DB_PATH
        with self.connection() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def execute(self, sql, params=()):
        with self.connection() as conn:
            return conn.execute(sql, params).lastrowid

    def query(self, sql, params=()):
        with self.connection() as conn:
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

    def query_one(self, sql, params=()):
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def run_transaction(self, steps):
        """Run several (sql, params) steps atomically. Returns each step's lastrowid."""
        with self.connection() as conn:
            return [conn.execute(sql, params).lastrowid for sql, params in steps]
