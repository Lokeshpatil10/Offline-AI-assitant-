#!/usr/bin/env python3
"""AccessControl: scopes document operations by workspace membership.

This is the single entry point the UI uses for anything document-related.
It composes DocumentService (records/indexing) with AuthService (who may see
what). Role and scope checks live here — never in the Streamlit layer.
"""

from __future__ import annotations

from app.auth.repository import ROLE_ADMIN, User
from app.auth.service import AuthService


class AccessControl:
    """Document operations with server-side workspace authorization."""

    def __init__(
        self,
        auth: AuthService,
        documents,
    ) -> None:
        self._auth = auth
        self._documents = documents

    # ------------------------------------------------------------------
    # visibility
    # ------------------------------------------------------------------
    def visible_document_ids(self, user: User) -> list[str]:
        """Document ids the user may read.

        Admin: every registered document. Member: documents in workspaces
        they belong to.
        """
        if user.role == ROLE_ADMIN:
            return [r.document_id for r in self._documents.list_documents()]

        granted: set[str] = set()
        for workspace_id in self._auth.repository.workspace_ids_for_user(user.user_id):
            granted.update(self._auth.repository.document_ids_for_workspace(workspace_id))
        return sorted(granted)

    def visible_documents(self, user: User) -> list:
        """Document records limited to what the user may read."""
        visible_ids = set(self.visible_document_ids(user))
        return [
            record
            for record in self._documents.list_documents()
            if record.document_id in visible_ids
        ]

    def can_read(self, user: User, document_id: str) -> bool:
        return document_id in self.visible_document_ids(user)

    # ------------------------------------------------------------------
    # mutations (admin only, enforced here)
    # ------------------------------------------------------------------
    def ingest(self, user: User, file_path, workspace_id: str | None = None):
        """Index a document; requires admin. Optionally place in a workspace."""
        if user.role != ROLE_ADMIN:
            from app.auth.exceptions import PermissionDeniedError

            raise PermissionDeniedError(
                "Only administrators can add documents."
            )
        result = self._documents.ingest_file(file_path)
        if workspace_id and result.record:
            self._auth.repository.assign_document(workspace_id, result.record.document_id)
        filename = result.record.filename if result.record else "unknown"
        self._auth.record(user, "document.ingest", filename, workspace_id or "-")
        return result

    def delete(self, user: User, document_id: str) -> bool:
        if user.role != ROLE_ADMIN:
            from app.auth.exceptions import PermissionDeniedError

            raise PermissionDeniedError("Only administrators can delete documents.")
        ok = self._documents.delete_document(document_id)
        if ok:
            self._auth.repository.unassign_document(document_id)
            self._auth.record(user, "document.delete", document_id)
        return ok

    # ------------------------------------------------------------------
    # asking (scoped server-side by workspace membership)
    # ------------------------------------------------------------------
    def ask(self, user: User, rag_pipeline, question: str, *, top_k: int = 4):
        """Answer a question, restricted to the user's workspace documents."""
        visible = self.visible_document_ids(user)
        if not visible:
            from app.rag.pipeline import NOT_FOUND_ANSWER, RAGResult

            return RAGResult(
                question=question,
                answer=NOT_FOUND_ANSWER,
                found=False,
            )
        result = rag_pipeline.answer(
            question,
            top_k=top_k,
            document_ids=visible,
        )
        self._auth.record(user, "question.ask", question.strip()[:200])
        return result