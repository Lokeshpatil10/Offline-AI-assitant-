"""Prompt building for the grounded RAG pipeline.

The prompts instruct the local model to answer strictly from the provided
document context, to say explicitly when the answer is not in the documents,
and to cite each supported claim with a source marker like [1].
"""

from __future__ import annotations

from app.retrieval.retriever import RetrievedChunk

SYSTEM_PROMPT = """You are a document-grounded assistant.

Rules:
- Answer ONLY using the document context provided below.
- If the context does not contain the information, reply: "I couldn't find this information in the uploaded documents."
- Do not invent facts, names, numbers, or page references that are not in the context.
- Cite the source of each claim by placing exactly the marker shown in the context, e.g. [1], right after each sentence that uses that piece of context. Use multiple markers like [1][3] when a claim draws on several pieces.
- Every sentence that makes a factual claim must end with at least one citation marker. Do not reuse markers you cannot find in the context.
- Be concise but complete; keep numbers and exact wording from the context.
"""


def format_context(chunks: list[RetrievedChunk]) -> str:
    """Render retrieved chunks as a numbered, cited context block."""
    lines: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        source = f"{chunk.document_name} - page {chunk.page_number}"
        lines.append(f"[{index}] ({source}) {chunk.text.strip()}")
    return "\n".join(lines)


def build_user_prompt(question: str, chunks: list[RetrievedChunk]) -> str:
    """Build the user-turn prompt: context first, then the question."""
    context = format_context(chunks)
    return f"Context:\n{context}\n\nQuestion: {question}\n\nAnswer:"