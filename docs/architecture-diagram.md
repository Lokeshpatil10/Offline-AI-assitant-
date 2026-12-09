# Architecture Diagram

The system is a **local-first RAG assistant**: Streamlit provides the UI,
a service layer enforces authorization and orchestrates document ingestion and
question answering, and everything (embeddings, vector store, app data, and
the LLM) lives on this machine — the only network traffic is to the user's own
Ollama server at `http://localhost:11434`.

A rendered diagram is generated into `docs/diagrams/` in two formats
(no external tools needed):

- `docs/diagrams/architecture.svg` — vector source of truth.
- `docs/diagrams/architecture.png` — 2x-resolution raster (works everywhere).
- Regenerate with `python scripts/generate_architecture_diagram.py` and
  `python scripts/render_architecture_png.py`.

The Markdown-compatible Mermaid version below mirrors the same layout for
renderers such as GitHub.

## Master diagram (PNG)

![Architecture](diagrams/architecture.png)

## Vector diagram (SVG)

`docs/diagrams/architecture.svg` (zoomable, embeddable in the README /
presentation):

```markdown
![Architecture](diagrams/architecture.svg)
```

## Mermaid version

```mermaid
flowchart TD
    U([User])

    subgraph UI["UI LAYER — Streamlit (app/main.py, app/ui/)"]
        M["Streamlit app — app/main.py (login gate, navigation, session)"]
        L[Login]
        D[Dashboard]
        P[Documents]
        A[Ask]
        AD[Admin]
    end

    subgraph SVC["APPLICATION / SERVICE LAYER"]
        AC[AccessControl<br/>workspace scope, admin checks]
        DS[DocumentService<br/>records, file copies, dedupe]
        RP[RAGPipeline<br/>retrieve, gate, ground]
        AS[AuthService<br/>users, RBAC, audit]
    end

    subgraph RAG["RETRIEVAL & GENERATION"]
        V[validate]
        LO[loaders pypdf]
        CH[chunking<br/>size + overlap]
        EMB[EmbeddingService<br/>SBERT all-MiniLM-L6-v2]
        CS[ChromaService<br/>writes / queries]
        RE[Retriever<br/>top-k, doc scoping]
        PB[Prompt builder<br/>prompts.py citations]
        OS[OllamaService<br/>HTTP /api/chat]
        OL[Ollama local server<br/>http://localhost:11434 / qwen2.5:1.5b]
    end

    subgraph DAT["DATA & STORES (data/)"]
        CD[(ChromaDB<br/>data/chroma, cosine)]
        DB[(SQLite app.db<br/>document records)]
        FS[(data/documents<br/>PDF copies)]
        AU[(SQLite auth.db<br/>users, workspaces, audit)]
    end

    EV[scripts/evaluate.py<br/>grounded vs baseline]

    U --> M
    M --> L & D & P & A & AD

    P --> AC
    A --> AC
    AC --> DS
    AC --> RP
    AC -.->|role & scope checks| AS

    L -.-> AS
    AD -.-> AS

    DS --> V --> LO --> CH --> EMB --> CS --> CD
    DS --> DB
    DS --> FS

    RP --> RE
    RE --> EMB
    RE --> CS
    RE -.->|ranked chunks| RP
    RP --> PB --> OS --> OL
    OL -.->|reply| RP

    AS --> AU

    EV -.->|scores| RP
    EV -.-> OL
```

## Walkthrough

1. **User** signs in through the Streamlit UI (`app/main.py`). On first run the
   admin account is bootstrapped from `.env` (`ADMIN_USERNAME` /
   `ADMIN_PASSWORD`) — see `app/auth/service.py`.
2. **Auth + RBAC.** Every document-touching action goes through
   `AccessControl` (`app/auth/access.py`), which consults `AuthService` /
   `SQLite auth.db` for role and workspace membership. Permissions are always
   enforced server-side; the UI never decides privilege itself.
3. **Ingestion (write path).** An admin uploads a PDF: `DocumentService`
   validates it (`app/ingestion/validation.py`), extracts pages with pypdf
   (`app/ingestion/loaders.py`), splits into overlapping chunks
   (`app/ingestion/chunking.py`), embeds them with the local Sentence
   Transformer (`app/embeddings/embedding_service.py`), stores vectors in
   ChromaDB (`app/vectorstore/chroma_service.py` → `data/chroma`), and records
   metadata in `SQLite app.db` plus a file copy in `data/documents`.
4. **Query (read path).** A question from the **Ask** page reaches
   `RAGPipeline.answer` (scoped to the user's visible documents). The
   `Retriever` embeds the question and runs a top-k search in ChromaDB.
5. **Relevance gate.** Chunks below `MIN_CHUNK_SIMILARITY` are discarded; if
   none pass, the pipeline returns "not found" **without** calling the LLM.
6. **Grounded generation.** Passing chunks are rendered into a numbered,
   citation-marked context (`app/llm/prompts.py`) and sent to the local model
   through `OllamaService` (`/api/chat`). The reply's `[n]` markers are mapped
   back to the actual retrieved chunks — never fabricated — to produce the
   answer + sources.
7. **Evaluation.** `scripts/evaluate.py` scores the same questions through the
   grounded pipeline and a no-context baseline so the effect of grounding is
   visible.

Everything inside the boundary in the diagram (`docs/diagrams/architecture.svg`)
runs on this machine; no document content is ever sent to an external API.