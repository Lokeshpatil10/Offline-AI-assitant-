from __future__ import annotations

import streamlit as st

from app.core.ollama_check import detect_ollama, resolve_model
from app.rag.pipeline import similarity_of
from app.ui.helpers import user_message_for
from app.ui.login import current_user

_HISTORY_KEY = "ask_history"


def _history() -> list[dict]:
    if _HISTORY_KEY not in st.session_state:
        st.session_state[_HISTORY_KEY] = []
    return st.session_state[_HISTORY_KEY]


def _push(question: str, answer: str, sources: list, found: bool, inspected: list) -> None:
    st.session_state[_HISTORY_KEY].append(
        {
            "question": question,
            "answer": answer,
            "sources": sources,
            "found": found,
            "inspected": inspected,
        }
    )


def render_ask(services) -> None:
    """Q&A tab: ask grounded questions, show real sources + retrieval."""
    user = current_user()
    if user is None:
        st.warning("Sign in to ask questions.")
        return

    st.subheader("Ask your documents")
    st.caption(
        "Answers are grounded in the documents you can access, by a local "
        "model. If the information isn't in those documents, the system "
        "says so."
    )

    ollama_status = detect_ollama(services.settings.ollama_base_url)
    if not ollama_status["running"]:
        st.error(
            "The local Ollama server is not running. Start Ollama "
            "(e.g. `ollama serve`), install a model with "
            "`ollama pull qwen2.5:1.5b`, then refresh."
        )
        return

    model = resolve_model(
        services.settings.ollama_base_url,
        services.settings.ollama_model,
        ollama_status["models"],
    )
    if not model:
        st.warning("No local model is installed. Pull one, e.g. `qwen2.5:1.5b`.")
        return
    st.caption(f"Model: `{model}` · top-k {services.settings.retrieval_top_k}"
               f" · min similarity {services.settings.min_chunk_similarity:.2f}")

    records = services.access.visible_documents(user)
    if not records:
        st.info("No documents are available to you yet — ask an administrator "
                "to assign document workspaces to your account.")
        return

    options = {f"{record.filename}": record.document_id for record in records}
    selected = st.multiselect(
        "Scope the answer to specific document(s)",
        options=list(options),
        default=list(options),
        format_func=lambda name: name,
    )
    if not selected:
        st.warning("Select at least one document to search.")
        return

    with st.form("ask_form", clear_on_submit=True):
        question = st.text_input(
            "Your question",
            placeholder="e.g. How many remote work days are allowed?",
        )
        submitted = st.form_submit_button("Ask", type="primary")

    if submitted and question.strip():
        with st.spinner("Retrieving and answering…"):
            try:
                result = services.access.ask(
                    user,
                    services.rag_pipeline(model),
                    question.strip(),
                    top_k=services.settings.retrieval_top_k,
                )
                _push(result.question, result.answer, result.sources, result.found,
                      result.inspected)
            except Exception as exc:  # surfaced for the user, not a raw traceback
                st.error(user_message_for(exc))

    st.divider()
    for item in reversed(_history()):
        st.markdown(f"**Q:** {item['question']}")
        st.markdown(f"**A:** {item['answer']}")
        if not item["found"]:
            st.caption("No matching content found in the selected documents.")
        elif item["sources"]:
            with st.expander(f"Sources ({len(item['sources'])})"):
                for idx, source in enumerate(item["sources"], start=1):
                    st.markdown(
                        f"**[{idx}] {source.document_name} — page {source.page_number}"
                        f"** (sim {source.similarity:.2f})"
                    )
                    st.code(source.text.strip(), language=None)
        else:
            st.caption("No sources attached to this answer.")
        if item["inspected"]:
            with st.expander("Retrieval inspection (what was ranked)"):
                for idx, chunk in enumerate(item["inspected"], start=1):
                    sim = similarity_of(chunk)
                    passed = sim >= services.settings.min_chunk_similarity
                    st.markdown(
                        f"[{idx}] `{chunk.document_name}` — page {chunk.page_number} — "
                        f"sim **{sim:.2f}** {'(used)' if passed else '(below threshold)'}"
                    )
                    st.code(chunk.text.strip(), language=None)
        st.divider()