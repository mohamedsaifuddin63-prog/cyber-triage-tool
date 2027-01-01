from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
from pathlib import Path


DEMO_ACCOUNTS = [
    ("admin", "Admin@123", "Admin", "Morgan Lee"),
    ("investigator", "Investigate@123", "Investigator", "Devansh Kamath"),
    ("viewer", "ViewOnly@123", "Viewer", "Priya Nair"),
]
PBKDF2_ROUNDS = 240_000


class AuthStore:
    """Local account storage for the desktop prototype; not a server auth system."""

    def __init__(self, path: str | Path | None = None):
        if path is None:
            root = Path(os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
            path = root / "ForensaraCyberTriage" / "auth.sqlite3"
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS accounts (
                    username TEXT PRIMARY KEY COLLATE NOCASE,
                    display_name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    salt BLOB NOT NULL,
                    password_hash BLOB NOT NULL
                )"""
            )
            if db.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 0:
                for username, password, role, display_name in DEMO_ACCOUNTS:
                    salt = secrets.token_bytes(16)
                    db.execute(
                        "INSERT INTO accounts VALUES (?, ?, ?, ?, ?)",
                        (username, display_name, role, salt, self._derive(password, salt)),
                    )

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    @staticmethod
    def _derive(password: str, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS)

    def account_exists(self, username: str) -> bool:
        with self._connect() as db:
            row = db.execute("SELECT 1 FROM accounts WHERE username = ?", (username.strip().lower(),)).fetchone()
        return row is not None

    def authenticate(self, username: str, password: str) -> dict[str, str] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM accounts WHERE username = ?", (username.strip().lower(),)).fetchone()
        if row is None:
            return None
        candidate = self._derive(password, row["salt"])
        if not hmac.compare_digest(candidate, row["password_hash"]):
            return None
        return {"username": row["username"], "display_name": row["display_name"], "role": row["role"]}

    def set_password(self, username: str, password: str) -> bool:
        salt = secrets.token_bytes(16)
        password_hash = self._derive(password, salt)
        with self._connect() as db:
            cursor = db.execute(
                "UPDATE accounts SET salt = ?, password_hash = ? WHERE username = ?",
                (salt, password_hash, username.strip().lower()),
            )
            return cursor.rowcount == 1
