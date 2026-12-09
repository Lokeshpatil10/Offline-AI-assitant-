#!/usr/bin/env python3
"""AuthService: authentication + Authorization decisions.

Every action that needs a role or a workspace scope takes the acting
``User`` as the first argument and enforces the permission here — the UI
never decides permissions itself and never accepts a client-supplied role.
"""

from __future__ import annotations

import uuid
from pathlib import Path

from app.auth.exceptions import (
    AuthError,
    PermissionDeniedError,
    UserAlreadyExistsError,
    WorkspaceNotFoundError,
)
from app.auth.password import random_hex_password
from app.auth.repository import (
    ROLE_ADMIN,
    ROLE_MEMBER,
    AuthRepository,
    User,
)


class AuthService:
    def __init__(self, auth_db_path: Path):
        self.repository = AuthRepository(auth_db_path)

    # ------------------------------------------------------------------
    # identity
    # ------------------------------------------------------------------
    def authenticate(self, username: str, password: str) -> User:
        """Verify credentials; raises InvalidCredentialsError on mismatch."""
        return self.repository.verify_credentials(username.strip(), password)

    def bootstrap_admin(self, username: str = "admin", password: str = "") -> dict:
        """Ensure at least one admin exists (first run).

        Returns {"user": User, "generated_password": bool, "password": str}.
        ``password`` is the real admin password (config value or the newly
        generated one); the UI shows it once on first run.
        """
        if self.repository.has_admin():
            record = next(
                r for r in self.repository.list_users() if r["role"] == ROLE_ADMIN
            )
            return {
                "user": User(
                    user_id=record["user_id"],
                    username=record["username"],
                    role=record["role"],
                    created_at=record["created_at"],
                ),
                "generated_password": False,
                "password": "",
            }
        if not password:
            password = random_hex_password()
            generated = True
        else:
            generated = False
        user = self.repository.create_user(
            user_id=str(uuid.uuid4()),
            username=username.strip() or "admin",
            password=password,
            role=ROLE_ADMIN,
        )
        return {"user": user, "generated_password": generated, "password": password}

    # ------------------------------------------------------------------
    # user management (admin only)
    # ------------------------------------------------------------------
    def _require_admin(self, actor: User | None) -> None:
        if actor is None or actor.role != ROLE_ADMIN:
            raise PermissionDeniedError("Administrator permission is required.")

    def create_user(self, actor: User, username: str, password: str, role: str) -> User:
        self._require_admin(actor)
        if role not in (ROLE_ADMIN, ROLE_MEMBER):
            raise AuthError(f"Invalid role '{role}'.")
        return self.repository.create_user(
            user_id=str(uuid.uuid4()),
            username=username.strip(),
            password=password,
            role=role,
        )

    def list_users(self, actor: User) -> list[dict]:
        self._require_admin(actor)
        return self.repository.list_users()

    def set_role(self, actor: User, user_id: str, role: str) -> User:
        """Change a user's role. Guards are similar to require_admin."""
        self._require_admin(actor)
        target = self.repository.find_by_id(user_id)
        if target is None:
            raise AuthError("User not found.")
        if (
            target["role"] == ROLE_ADMIN
            and role != ROLE_ADMIN
            and not self._has_other_admin(target["user_id"])
        ):
            raise AuthError("Cannot demote the last administrator.")
        self.repository.set_role(user_id, role)
        return User(
            user_id=target["user_id"],
            username=target["username"],
            role=role,
            created_at=target["created_at"],
        )

    def _has_other_admin(self, exclude_user_id: str) -> bool:
        admins = [r for r in self.repository.list_users() if r["role"] == ROLE_ADMIN]
        return any(a["user_id"] != exclude_user_id for a in admins)

    # ------------------------------------------------------------------
    # workspaces (admin manages; members are scoped)
    # ------------------------------------------------------------------
    def create_workspace(self, actor: User, name: str) -> dict:
        self._require_admin(actor)
        cleaned = name.strip()
        if not cleaned:
            raise AuthError("Workspace name cannot be empty.")
        return self.repository.create_workspace(str(uuid.uuid4()), cleaned)

    def list_workspaces(self, actor: User) -> list[dict]:
        self._require_admin(actor)
        return self.repository.list_workspaces()

    def delete_workspace(self, actor: User, workspace_id: str) -> None:
        self._require_admin(actor)
        if self.repository.find_workspace(workspace_id) is None:
            raise WorkspaceNotFoundError("Workspace not found.")
        self.repository.delete_workspace(workspace_id)

    def add_member(self, actor: User, workspace_id: str, user_id: str) -> None:
        self._require_admin(actor)
        self._validate_workspace(workspace_id)
        if self.repository.find_by_id(user_id) is None:
            raise AuthError("User not found.")
        self.repository.add_member(workspace_id, user_id)

    def remove_member(self, actor: User, workspace_id: str, user_id: str) -> None:
        self._require_admin(actor)
        self.repository.remove_member(workspace_id, user_id)

    def list_members(self, actor: User, workspace_id: str) -> list[str]:
        self._require_admin(actor)
        self._validate_workspace(workspace_id)
        return self.repository.list_members(workspace_id)

    def assign_document(self, actor: User, workspace_id: str, document_id: str) -> None:
        self._require_admin(actor)
        self._validate_workspace(workspace_id)
        self.repository.assign_document(workspace_id, document_id)

    def unassign_document(self, actor: User, document_id: str) -> None:
        self._require_admin(actor)
        self.repository.unassign_document(document_id)

    def workspace_ids_for_document(self, document_id: str) -> list[str]:
        return self.repository.workspace_ids_for_document(document_id)

    def _validate_workspace(self, workspace_id: str) -> None:
        if self.repository.find_workspace(workspace_id) is None:
            raise WorkspaceNotFoundError("Workspace not found.")

    # ------------------------------------------------------------------
    # audit
    # ------------------------------------------------------------------
    def record(self, actor: User | None, action: str, resource: str = "", detail: str = "") -> None:
        """Append an audit row. Safe for login failures (actor may be None)."""
        self.repository.record_audit(
            user_id=actor.user_id if actor else None,
            username=actor.username if actor else None,
            action=action,
            resource=resource,
            detail=detail,
        )

    def list_audit(self, actor: User, limit: int = 100) -> list[dict]:
        self._require_admin(actor)
        return self.repository.list_audit(limit)