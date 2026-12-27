#!/usr/bin/env python3
"""Auth + RBAC: users, roles, workspaces, audit. (Phase 7)

Session handling is left to the Streamlit layer (ephemeral, per-browser),
but all *authorization decisions* live in these services — the UI never
enforces permissions on its own and never trusts client-supplied roles.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from app.auth.exceptions import (
    AuthError,
    InvalidCredentialsError,
    PermissionDeniedError,
    UserAlreadyExistsError,
    WorkspaceNotFoundError,
)
from app.auth.password import hash_password, verify_password

ROLE_ADMIN = "admin"
ROLE_MEMBER = "member"
VALID_ROLES = (ROLE_ADMIN, ROLE_MEMBER)


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class User:
    """An authenticated user with a server-verified role."""

    user_id: str
    username: str
    role: str
    created_at: str


class AuthRepository:
    """SQLite persistence for users, workspaces, memberships, audit rows."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    username TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('admin', 'member')),
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS workspaces (
                    workspace_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS workspace_members (
                    workspace_id TEXT NOT NULL REFERENCES workspaces(workspace_id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    PRIMARY KEY (workspace_id, user_id)
                );

                CREATE TABLE IF NOT EXISTS workspace_documents (
                    workspace_id TEXT NOT NULL REFERENCES workspaces(workspace_id) ON DELETE CASCADE,
                    document_id TEXT NOT NULL,
                    PRIMARY KEY (workspace_id, document_id)
                );

                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT,
                    username TEXT,
                    action TEXT NOT NULL,
                    resource TEXT,
                    detail TEXT,
                    created_at TEXT NOT NULL
                );
                """
            )
            conn.commit()

    # --- users ---------------------------------------------------------
    def create_user(self, user_id, username, password, role) -> User:
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT 1 FROM users WHERE username = ?", (username,)
            ).fetchone()
            if existing:
                raise UserAlreadyExistsError(
                    f"A user named '{username}' already exists."
                )
            now = _utcnow()
            conn.execute(
                "INSERT INTO users (user_id, username, password_hash, role, created_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (user_id, username, hash_password(password), role, now),
            )
            conn.commit()
        return User(user_id=user_id, username=username, role=role, created_at=now)

    def find_by_username(self, username: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
        return dict(row) if row else None

    def find_by_id(self, user_id: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE user_id = ?", (user_id,)
            ).fetchone()
        return dict(row) if row else None

    def list_users(self) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM users ORDER BY username"
            ).fetchall()
        return [dict(r) for r in rows]

    def count_users(self) -> int:
        with self._connect() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM users").fetchone()[0])

    def has_admin(self) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM users WHERE role = ? LIMIT 1", (ROLE_ADMIN,)
            ).fetchone()
        return row is not None

    def verify_credentials(self, username: str, password: str) -> User:
        record = self.find_by_username(username)
        if record is None or not verify_password(password, record["password_hash"]):
            raise InvalidCredentialsError("Invalid username or password.")
        return User(
            user_id=record["user_id"],
            username=record["username"],
            role=record["role"],
            created_at=record["created_at"],
        )

    def set_password(self, user_id: str, password: str) -> None:
        """Replace a user's password hash (used by offline admin recovery)."""
        with self._connect() as conn:
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE user_id = ?",
                (hash_password(password), user_id),
            )
            conn.commit()

    def set_role(self, user_id: str, role: str) -> None:
        if role not in VALID_ROLES:
            raise AuthError(f"Invalid role '{role}'.")
        with self._connect() as conn:
            conn.execute(
                "UPDATE users SET role = ? WHERE user_id = ?", (role, user_id)
            )
            conn.commit()

    # --- workspaces ----------------------------------------------------
    def create_workspace(self, workspace_id: str, name: str) -> dict:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO workspaces (workspace_id, name, created_at) VALUES (?, ?, ?)",
                (workspace_id, name, _utcnow()),
            )
            conn.commit()
        return self.find_workspace(workspace_id) or {
            "workspace_id": workspace_id,
            "name": name,
        }

    def list_workspaces(self) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT workspace_id, name, created_at FROM workspaces ORDER BY name"
            ).fetchall()
        return [dict(r) for r in rows]

    def find_workspace(self, workspace_id: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM workspaces WHERE workspace_id = ?", (workspace_id,)
            ).fetchone()
        return dict(row) if row else None

    def delete_workspace(self, workspace_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM workspaces WHERE workspace_id = ?", (workspace_id,)
            )
            conn.commit()

    def add_member(self, workspace_id: str, user_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO workspace_members (workspace_id, user_id)"
                " VALUES (?, ?)",
                (workspace_id, user_id),
            )
            conn.commit()

    def remove_member(self, workspace_id: str, user_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM workspace_members WHERE workspace_id = ? AND user_id = ?",
                (workspace_id, user_id),
            )
            conn.commit()

    def list_members(self, workspace_id: str) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT user_id FROM workspace_members WHERE workspace_id = ?",
                (workspace_id,),
            ).fetchall()
        return [r["user_id"] for r in rows]

    def workspace_ids_for_user(self, user_id: str) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT workspace_id FROM workspace_members WHERE user_id = ?",
                (user_id,),
            ).fetchall()
        return [r["workspace_id"] for r in rows]

    # --- document scoping ----------------------------------------------
    def assign_document(self, workspace_id: str, document_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO workspace_documents (workspace_id, document_id)"
                " VALUES (?, ?)",
                (workspace_id, document_id),
            )
            conn.commit()

    def unassign_document(self, document_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM workspace_documents WHERE document_id = ?", (document_id,)
            )
            conn.commit()

    def document_ids_for_workspace(self, workspace_id: str) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT document_id FROM workspace_documents WHERE workspace_id = ?",
                (workspace_id,),
            ).fetchall()
        return [r["document_id"] for r in rows]

    def workspace_ids_for_document(self, document_id: str) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT workspace_id FROM workspace_documents WHERE document_id = ?",
                (document_id,),
            ).fetchall()
        return [r["workspace_id"] for r in rows]

    # --- audit ----------------------------------------------------------
    def record_audit(self, user_id, username, action, resource, detail) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO audit_log (user_id, username, action, resource, detail, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, username, action, resource, detail, _utcnow()),
            )
            conn.commit()

    def list_audit(self, limit: int = 100) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]