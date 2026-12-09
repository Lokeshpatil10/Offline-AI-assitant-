from __future__ import annotations

import tempfile
import uuid
from pathlib import Path

import streamlit as st

from app.auth.exceptions import PermissionDeniedError
from app.auth.repository import ROLE_ADMIN
from app.ui.helpers import user_message_for
from app.ui.login import current_user


def _save_upload(uploaded) -> Path:
    """Persist an uploaded file to a temporary location for ingestion.

    The original filename is preserved so the document record shows the
    user's name; the staging directory is a throwaway per-session folder.
    """
    staging_dir = Path(tempfile.gettempdir()) / f"rag_stage_{uuid.uuid4().hex}"
    staging_dir.mkdir(parents=True, exist_ok=True)
    target = staging_dir / uploaded.name
    target.write_bytes(uploaded.getvalue())
    return target


def render_documents(services) -> None:
    """Document management tab: upload, list, delete."""
    user = current_user()
    if user is None:
        st.warning("Sign in to manage documents.")
        return

    st.subheader("Documents")
    st.caption("Upload PDF files to index them for question answering.")

    user_is_admin = user.role == ROLE_ADMIN
    if not user_is_admin:
        st.info("Only administrators can add or remove documents. You can view "
                "the ones in your workspaces below.")

    uploaded = st.file_uploader(
        "Choose PDF file(s)",
        type=["pdf"],
        accept_multiple_files=True,
        help="Scanned (image-only) PDFs without a text layer are rejected.",
        disabled=not user_is_admin,
    )
    if uploaded and st.button("Index uploaded files", type="primary"):
        total_new = 0
        for file in uploaded:
            staging = _save_upload(file)
            try:
                services.access.ingest(user, staging)
                total_new += 1
                st.success(f"Indexed `{file.name}`")
            except Exception as exc:  # surfaced per-file; keep going for the rest
                st.error(f"`{file.name}`: {user_message_for(exc)}")
            finally:
                staging.unlink(missing_ok=True)
                staging.parent.rmdir() if staging.parent.exists() else None
        if total_new:
            st.rerun()

    st.divider()
    st.markdown("**Indexed documents**")
    records = services.access.visible_documents(user)
    if not records:
        st.info("No documents available to you yet.")
        return

    for record in records:
        with st.container(border=True):
            col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
            col1.markdown(f"**{record.filename}**")
            col2.caption(f"{record.num_pages} pages")
            col3.caption(f"{record.num_chunks} chunks")
            delete_clicked = col4.button(
                "Delete", key=f"del-{record.document_id}", disabled=not user_is_admin
            )
            if delete_clicked:
                try:
                    services.access.delete(user, record.document_id)
                    st.success(f"Deleted `{record.filename}`")
                    st.rerun()
                except PermissionDeniedError as exc:
                    st.error(user_message_for(exc))