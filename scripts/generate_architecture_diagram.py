#!/usr/bin/env python3
"""Render the project architecture as a self-contained SVG.

Deterministic and offline: no external rendering tools are needed. The SVG
mirrors docs/architecture-diagram.md (which ships the same diagram as Mermaid
for GitHub renderers).

Output: docs/diagrams/architecture.svg

Run:  python scripts/generate_architecture_diagram.py
"""

from __future__ import annotations

from pathlib import Path

OUT_PATH = Path(__file__).resolve().parents[1] / "docs" / "diagrams" / "architecture.svg"

W, H = 1340, 820

UI_FILL, UI_STROKE, UI_TEXT = "#e0f2fe", "#0284c7", "#075985"
SVC_FILL, SVC_STROKE, SVC_TEXT = "#dcfce7", "#16a34a", "#14532d"
RAG_FILL, RAG_STROKE, RAG_TEXT = "#ede9fe", "#7c3aed", "#4c1d95"
DATA_FILL, DATA_STROKE, DATA_TEXT = "#fef3c7", "#d97706", "#78350f"
OLLAMA_FILL, OLLAMA_STROKE, OLLAMA_TEXT = "#fef08a", "#ca8a04", "#713f12"
EVAL_FILL, EVAL_STROKE, EVAL_TEXT = "#fee2e2", "#dc2626", "#7f1d1d"
EDGE = "#475569"
EDGE_SOFT = "#64748b"
BAND = "#f8fafc"


def _colored_marker(marker_id: str, color: str) -> str:
    return (
        f'<marker id="{marker_id}" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="7" markerHeight="7" orient="auto-start-reverse" '
        f'fill="{color}">'
        '<path d="M 0 0 L 10 5 L 0 10 z"/></marker>'
    )


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _text_block(cx: float, y: float, title: str, sub, fs: int, fill: str, color: str) -> str:
    weight = "font-weight=" + '"600"'
    lines = []
    if sub is None:
        lines.append(
            f'<text x="{cx:.0f}" y="{y + fs * 0.35:.0f}" font-size="{fs}" '
            f'fill="{color}" text-anchor="middle" '
            f'font-family="Segoe UI, Arial, sans-serif" {weight}>{esc(title)}</text>'
        )
    else:
        lines.append(
            f'<text x="{cx:.0f}" y="{y + fs * 0.25:.0f}" font-size="{fs}" '
            f'fill="{color}" text-anchor="middle" '
            f'font-family="Segoe UI, Arial, sans-serif" {weight}>{esc(title)}</text>'
        )
        lines.append(
            f'<text x="{cx:.0f}" y="{y + fs * 1.45:.0f}" font-size="{fs - 2}" '
            f'fill="{color}" text-anchor="middle" opacity="0.85" '
            f'font-family="Segoe UI, Arial, sans-serif">{esc(sub)}</text>'
        )
    return "\n".join(lines)


def box(x, y, w, h, title, sub=None, fill="#fff", stroke="#666", fs=13):
    cx = x + w / 2
    cy = y + h / 2
    center = cy - 7 if sub is not None else cy
    return (
        f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="9" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
        + _text_block(cx, center, title, sub, fs, fill, stroke)
    )


def oval(x, y, w, h, title, fill="#fff", stroke="#666"):
    cx = x + w / 2
    return (
        f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{h / 2 - 2:.0f}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
        + _text_block(cx, y + h / 2, title, None, 13, fill, stroke)
    )


def lane(x, y, w, h, label_text):
    return (
        f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="14" '
        f'fill="{BAND}" fill-opacity="0.55" stroke="#cbd5e1" stroke-width="1.2" '
        'stroke-dasharray="6 4"/>'
        f'<text x="{x + 12:.0f}" y="{y + 18:.0f}" font-size="12" font-weight="700" '
        'fill="#334155" opacity="0.9" font-family="Segoe UI, Arial, sans-serif" '
        'letter-spacing="0.5">' + esc(label_text) + "</text>"
    )


def _marker_for(color: str) -> str:
    return {
        EDGE: "ah-edge",
        EDGE_SOFT: "ah-soft",
        EVAL_STROKE: "ah-eval",
    }.get(color, "ah-edge")


def arrow(x1, y1, x2, y2, color=EDGE, dashed=False, width=1.6):
    dash = ' stroke-dasharray="6 4"' if dashed else ""
    return (
        f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" '
        f'stroke="{color}" stroke-width="{width}"{dash} marker-end="url(#{_marker_for(color)})"/>'
    )


def path(points, color=EDGE, dashed=False, width=1.6):
    d = " ".join(f"L {x:.0f} {y:.0f}" for x, y in points[1:])
    dash = ' stroke-dasharray="6 4"' if dashed else ""
    return (
        f'<path d="M {points[0][0]:.0f} {points[0][1]:.0f} {d}" fill="none" '
        f'stroke="{color}" stroke-width="{width}"{dash} marker-end="url(#{_marker_for(color)})"/>'
    )


def label(x, y, text, dy=0):
    w = max(58, 8.6 * len(text) + 14)
    return (
        f'<rect x="{x - w / 2:.0f}" y="{y - 10 + dy:.0f}" width="{w:.0f}" height="16" '
        'rx="4" fill="#ffffff" fill-opacity="0.92" stroke="#e2e8f0" stroke-width="0.5"/>'
        f'<text x="{x:.0f}" y="{y + 4 + dy:.0f}" font-size="11" fill="#475569" '
        'font-family="Segoe UI, Arial, sans-serif" text-anchor="middle">'
        f"{esc(text)}</text>"
    )


def build() -> str:
    parts: list[str] = []
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
                 f'viewBox="0 0 {W} {H}">')
    parts.append(_colored_marker("ah-edge", EDGE))
    parts.append(_colored_marker("ah-soft", EDGE_SOFT))
    parts.append(_colored_marker("ah-eval", EVAL_STROKE))

    # --- outer local-machine boundary ---
    parts.append(
        f'<rect x="18" y="12" width="{W - 36:.0f}" height="{H - 28:.0f}" rx="16" '
        'fill="none" stroke="#0f172a" stroke-opacity="0.25" stroke-width="2" '
        'stroke-dasharray="10 6"/>'
        '<text x="34" y="30" font-size="13" font-weight="700" fill="#0f172a" '
        'opacity="0.7" font-family="Segoe UI, Arial, sans-serif">'
        "LOCAL MACHINE BOUNDARY \u2014 runs entirely on this machine; the only "
        "network talk is to the user's own Ollama at localhost:11434</text>"
    )

    # --- lane bands ---
    parts.append(lane(30, 105, 1280, 152, "UI LAYER \u2014 Streamlit (app/main.py, app/ui/)"))
    parts.append(lane(30, 285, 1280, 96, "APPLICATION / SERVICE LAYER (app/auth, app/documents, app/rag)"))
    parts.append(lane(30, 455, 1280, 168, "RETRIEVAL & GENERATION (app/ingestion, app/embeddings, app/vectorstore, app/retrieval, app/llm)"))
    parts.append(lane(30, 685, 1280, 104, "DATA & STORES (data/)"))

    # --- UI layer ---
    parts.append(oval(595, 47, 150, 46, "User", fill=UI_FILL, stroke=UI_STROKE))
    parts.append(box(470, 130, 400, 42, "Streamlit app \u2014 app/main.py (login gate, navigation, session)"))
    parts.append(box(150, 205, 130, 38, "Login", fill=UI_FILL, stroke=UI_STROKE))
    parts.append(box(300, 205, 130, 38, "Dashboard", fill=UI_FILL, stroke=UI_STROKE))
    parts.append(box(450, 205, 130, 38, "Documents", fill=UI_FILL, stroke=UI_STROKE))
    parts.append(box(600, 205, 130, 38, "Ask", fill=UI_FILL, stroke=UI_STROKE))
    parts.append(box(750, 205, 130, 38, "Admin", fill=UI_FILL, stroke=UI_STROKE))

    # --- service layer ---
    parts.append(box(120, 300, 210, 56, "AccessControl", "workspace scope, admin checks", fill=SVC_FILL, stroke=SVC_STROKE))
    parts.append(box(400, 300, 190, 56, "DocumentService", "records, file copies, dedupe", fill=SVC_FILL, stroke=SVC_STROKE))
    parts.append(box(660, 300, 190, 56, "RAGPipeline", "retrieve, gate, ground", fill=SVC_FILL, stroke=SVC_STROKE))
    parts.append(box(920, 300, 180, 56, "AuthService", "users, RBAC, audit", fill=SVC_FILL, stroke=SVC_STROKE))

    # --- retrieval & generation ---
    parts.append(box(90, 470, 140, 40, "validate", fill=RAG_FILL, stroke=RAG_STROKE))
    parts.append(box(245, 470, 140, 40, "loaders (pypdf)", fill=RAG_FILL, stroke=RAG_STROKE))
    parts.append(box(400, 470, 140, 40, "chunking", "size + overlap", fill=RAG_FILL, stroke=RAG_STROKE))
    parts.append(box(590, 470, 180, 40, "EmbeddingService", "SBERT all-MiniLM-L6-v2", fill=RAG_FILL, stroke=RAG_STROKE))
    parts.append(box(820, 470, 150, 40, "ChromaService", "writes / queries", fill=RAG_FILL, stroke=RAG_STROKE))
    parts.append(box(590, 545, 180, 40, "Retriever", "top-k, doc scoping", fill=RAG_FILL, stroke=RAG_STROKE))
    parts.append(box(150, 545, 200, 40, "Prompt builder", "prompts.py (citations)", fill=RAG_FILL, stroke=RAG_STROKE))
    parts.append(box(820, 545, 190, 40, "OllamaService", "HTTP /api/chat", fill=RAG_FILL, stroke=RAG_STROKE))
    parts.append(box(1080, 540, 200, 66, "Ollama (local server)", "http://localhost:11434 / qwen2.5:1.5b (configurable)", fill=OLLAMA_FILL, stroke=OLLAMA_STROKE))

    # --- data layer ---
    parts.append(box(110, 700, 180, 56, "ChromaDB", "data/chroma, cosine, persistent", fill=DATA_FILL, stroke=DATA_STROKE))
    parts.append(box(360, 700, 190, 56, "SQLite app.db", "document records", fill=DATA_FILL, stroke=DATA_STROKE))
    parts.append(box(620, 700, 150, 56, "data/documents", "original PDF copies", fill=DATA_FILL, stroke=DATA_STROKE))
    parts.append(box(830, 700, 180, 56, "SQLite auth.db", "users, workspaces, audit", fill=DATA_FILL, stroke=DATA_STROKE))
    parts.append(box(1070, 700, 180, 56, "scripts/evaluate.py", "grounded vs baseline", fill=EVAL_FILL, stroke=EVAL_STROKE))

    # --- arrows: user -> UI -> pages bus ---
    parts.append(arrow(670, 93, 670, 130))
    parts.append(path([(670, 172), (670, 196), (215, 196)]))
    for cx in (215, 365, 515, 665, 815):
        parts.append(arrow(cx, 196, cx, 205))

    # --- pages -> services ---
    parts.append(path([(515, 243), (515, 268), (210, 268), (210, 300)]))   # Documents -> AccessControl
    parts.append(path([(665, 243), (665, 276), (250, 276), (250, 300)]))   # Ask -> AccessControl
    parts.append(path([(215, 243), (215, 268), (1050, 268), (1050, 300)], color=EDGE_SOFT, dashed=True))  # Login -> AuthService
    parts.append(path([(815, 243), (815, 268), (1010, 268), (1010, 300)], color=EDGE_SOFT, dashed=True))  # Admin -> AuthService

    # --- service layer wiring ---
    parts.append(arrow(330, 328, 400, 328, color=EDGE))                     # AccessControl -> DocumentService
    parts.append(path([(240, 356), (240, 384), (755, 384), (755, 356)]))    # AccessControl -> RAGPipeline
    parts.append(label(540, 379, "scoped ask()"))
    parts.append(path([(120, 345), (120, 375), (1090, 375), (1090, 356)], color=EDGE_SOFT))  # AccessControl -> AuthService
    parts.append(label(640, 371, "role & scope checks", dy=4))

    # --- data connectors (via free corridors, some crossings are deliberate) ---
    parts.append(path([(440, 356), (440, 395), (565, 395), (565, 630), (455, 630), (455, 700)], color=EDGE_SOFT))
    parts.append(label(565, 500, "doc record"))
    parts.append(path([(510, 356), (510, 395), (800, 395), (800, 660), (695, 660), (695, 700)], color=EDGE_SOFT))
    parts.append(label(800, 500, "PDF copy"))
    parts.append(path([(1010, 356), (1010, 395), (1030, 395), (1030, 660), (920, 660), (920, 700)], color=EDGE_SOFT))
    parts.append(label(1030, 520, "users / workspaces / audit"))

    # --- DocumentService -> ingestion ---
    parts.append(path([(495, 356), (495, 420), (160, 420), (160, 470)]))

    # --- ingestion chain ---
    parts.append(arrow(160, 510, 245, 510, color=EDGE_SOFT))
    parts.append(arrow(385, 510, 400, 510, color=EDGE_SOFT))
    parts.append(arrow(540, 510, 590, 510, color=EDGE_SOFT))
    parts.append(arrow(770, 490, 820, 490, color=EDGE_SOFT))  # EmbeddingService -> ChromaService

    # --- ChromaService -> ChromaDB persist ---
    parts.append(path([(895, 510), (895, 528), (205, 528), (205, 700)], color=EDGE_SOFT))
    parts.append(label(560, 522, "write vectors"))

    # --- query path ---
    parts.append(arrow(680, 545, 680, 510, color=EDGE_SOFT))   # Retriever -> EmbeddingService (embed query)
    parts.append(arrow(770, 565, 830, 505, color=EDGE_SOFT))   # Retriever -> ChromaService (top-k)
    parts.append(path([(590, 565), (590, 640), (1012, 640), (1012, 370), (850, 370), (850, 356)], color=EDGE, dashed=True))
    parts.append(label(830, 664, "ranked chunks"))

    # --- RAGPipeline -> prompt builder -> OllamaService -> Ollama ---
    parts.append(path([(690, 356), (690, 428), (250, 428), (250, 545)], color=EDGE_SOFT))  # build prompt
    parts.append(label(420, 422, "build prompt"))
    parts.append(path([(350, 585), (350, 620), (915, 620), (915, 585)], color=EDGE_SOFT))  # chat request
    parts.append(label(620, 614, "chat request", dy=2))
    parts.append(arrow(1010, 565, 1080, 545, color=EDGE))                                  # OllamaService -> Ollama

    # --- reply (Ollama back to pipeline) ---
    parts.append(path([(1180, 540), (1180, 428), (820, 428), (820, 356)], color=EDGE_SOFT, dashed=True))
    parts.append(label(1180, 470, "reply"))

    # --- evaluation harness ---
    parts.append(path([(1170, 700), (1170, 440), (840, 440), (840, 356)], color=EVAL_STROKE, dashed=True))
    parts.append(label(1005, 434, "scores grounded vs baseline"))
    parts.append(path([(1130, 700), (1130, 606)], color=EVAL_STROKE, dashed=True))

    # --- footer note ---
    parts.append(
        '<text x="34" y="816" font-size="11" fill="#64748b" '
        'font-family="Segoe UI, Arial, sans-serif">'
        "Generated by scripts/generate_architecture_diagram.py \u2014 channels mirror the "
        "service calls enforced in app/ source. Solid = primary data/control flow; "
        "dashed = inspection / return / scope flows. Some lines cross deliberately to "
        "keep the layout compact.</text>"
    )

    parts.append("</svg>")
    return "\n".join(parts)


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(build(), encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()