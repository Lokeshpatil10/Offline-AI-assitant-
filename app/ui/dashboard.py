from __future__ import annotations

import streamlit as st

from app.auth.repository import ROLE_ADMIN
from app.core.ollama_check import detect_ollama
from app.ui.login import current_user
from app.ui.services import Services


def render_dashboard(services: Services) -> None:
    """Overview tab: environment, Ollama status, indexed-document summary."""
    user = current_user()
    if user is None:
        st.warning("Sign in to view the dashboard.")
        return

    settings = services.settings
    st.subheader("Overview")

    col1, col2, col3 = st.columns(3)
    docs = services.access.visible_documents(user)
    col1.metric("Documents available to you", len(docs))
    col2.metric(
        "Pages",
        sum(record.num_pages for record in docs),
    )
    vector_counts = "global" if user.role == ROLE_ADMIN else "your workspaces"
    col3.metric(f"Vector chunks ({vector_counts})", services.vector_store.count())

    st.divider()

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**Ollama (local LLM)**")
        ollama = detect_ollama(settings.ollama_base_url)
        st.write(f"Server: {':green[Running]' if ollama['running'] else ':red[Not running]'}")
        st.write(f"Models installed: {len(ollama['models'])}")
        if ollama["models"]:
            st.write("Installed models:")
            for name in sorted(ollama["models"]):
                st.write(f"- {name}")
        else:
            st.info("Install a model, e.g. `ollama pull qwen2.5:1.5b`.")
        st.write(f"Configured model: `{settings.ollama_model or 'auto'} `")
    with col_b:
        st.markdown("**Embeddings**")
        st.write(f"Model: `{settings.embedding_model_name}`")
        st.write(f"Retrieval top-k: `{settings.retrieval_top_k}`")
        st.markdown("**Storage**")
        st.write(f"Chroma: `{settings.chroma_dir}`")
        st.write(f"SQLite (app): `{settings.db_path}`")
        st.write(f"SQLite (accounts): `{settings.auth_db_path}`")

    st.divider()
    if not docs:
        st.info("No documents indexed yet. Add documents in the Documents tab.")
    else:
        st.markdown("**Indexed documents**")
        for record in docs:
            st.markdown(
                f"- **{record.filename}** — {record.num_pages} pages, "
                f"{record.num_chunks} chunks ({record.created_at[:10]})"
            )