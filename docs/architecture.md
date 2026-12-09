# Architecture

Layout is per the section outline; refined as phases are implemented.

## Diagrams & deep dives

- **Rendered across-diagram:** `docs/diagrams/architecture.png` (raster)
  and `docs/diagrams/architecture.svg` (vector). Regenerate with
  `python scripts/generate_architecture_diagram.py` +
  `python scripts/render_architecture_png.py`.
- **Mermaid diagram + walkthrough:** `docs/architecture-diagram.md`.
- **How the local LLM is used:** `docs/how-it-works-ollama.md`.

## Component view

```mermaid
flowchart TD
    user([User])

    subgraph local["Local machine (no external services)"]
        ui[Streamlit UI<br/>app/ui, app/main.py]
        auth[Auth + RBAC<br/>app/auth]
        docs[DocumentService<br/>app/documents]
        rag[RAGPipeline<br/>app/rag]
        ingest[Ingestion<br/>validate / load / chunk]
        emb[EmbeddingService<br/>all-MiniLM-L6-v2]
        retr[Retriever]
        prompts[Prompt builder<br/>app/llm/prompts.py]
        ollama[Ollama local LLM]
        chroma[(ChromaDB<br/>data/chroma)]
        appdb[(SQLite app.db<br/>document records)]
        authdb[(SQLite auth.db<br/>users / workspaces / audit)]
    end

    eval[scripts/evaluate.py]

    user --> ui
    ui --> auth
    ui --> docs
    ui --> rag
    docs --> ingest
    ingest --> emb
    emb --> chroma
    rag --> retr
    retr --> emb
    retr --> chroma
    rag --> prompts
    rag --> ollama
    docs --> appdb
    auth --> authdb
    eval --> rag
    eval --> ollama
```

Everything inside the boundary runs locally. The only network access is to
the user's own `localhost` Ollama server; document content never leaves the
machine. See the README for the privacy notes on first-time model downloads.

## Layer view

```
UI (Streamlit)
  -> application/service layer
      -> ingestion   (validation, PDF loading, chunking, metadata)  [DONE: Phase 2]
      -> documents   (DocumentService + SQLite repository)          [DONE: Phase 2]
      -> embeddings  (all-MiniLM-L6-v2, local)                      [DONE: Phase 3]
      -> vectorstore (ChromaDB, persisted)                          [DONE: Phase 3]
      -> retrieval   (semantic top-k search)                        [DONE: Phase 3]
      -> llm         (Ollama client, prompts)                       [DONE: Phase 4]
      -> rag         (pipeline orchestrator)                        [DONE: Phase 4]
      -> ui pages    (Dashboard, Documents, Ask)                    [DONE: Phase 5]
  -> auth / audit / workspaces services                              [DONE: Phase 7]
  -> evaluation  (metrics + grounded-vs-baseline harness)            [DONE: Phase 8]
```

## App data

- Document records: `data/app.db` (SQLite, table `documents`) — id, filename,
  file hash (for duplicate detection), page/chunk counts, status, timestamps.
- Accounts / RBAC: `data/auth.db` (SQLite — users, workspaces, memberships,
  workspace documents, audit log).
- Stored file copies: `data/documents/<document_id>.pdf`.
- Vector store: `data/chroma/` (ChromaDB, cosine space). Demo runs use the
  isolated `data/demo/` / `data/demo_ui/` workspaces so they never pollute
  real data.

## Ingestion pipeline (Phase 2)

```
PDF file
  -> validate (extension, PDF header, size)          app/ingestion/validation.py
  -> extract text per page (page numbers kept)       app/ingestion/loaders.py
  -> chunk          (configurable size + overlap)    app/ingestion/chunking.py
  -> metadata per chunk (doc_id, name, page, chunk)  app/ingestion/chunking.py
  -> duplicate check (SHA-256 vs registry)           app/documents/document_service.py
  -> persist record + file copy                      app/documents/document_repository.py
```

## Embeddings + retrieval (Phase 3)

```
chunks  -> EmbeddingService (local Sentence Transformer)  app/embeddings/embedding_service.py
         -> ChromaService.add_chunks                      app/vectorstore/chroma_service.py

question -> embed_query -> ChromaService.query(top_k)     app/retrieval/retriever.py
         -> RetrievedChunk(text, doc, page, distance)
```

## RAG + Ollama (Phase 4)

```
question
  -> Retriever.retrieve                                 app/retrieval/retriever.py
  -> build_user_prompt(context, question)               app/llm/prompts.py
  -> OllamaService.chat(system+user, temperature)       app/llm/ollama_service.py
  -> RAGPipeline.answer -> RAGResult(answer, sources)   app/rag/pipeline.py
```

Grounding rules are enforced in the pipeline: no retrieved chunks means a
definitive "couldn't find" result with no LLM call; `[n]` citation markers in
the reply are mapped back to the actual retrieved chunks (never fabricated);
if the model itself states it couldn't find the info, `found=False` and no
sources are attached. LLM is local via Ollama, model/temperature/tokens all
configurable.

## Advanced RAG (Phase 6)

```
Retriever -> top-k chunks (with distance)
  -> similarity gate (1 - cosine distance >= MIN_CHUNK_SIMILARITY)
       |  none pass                      -> "not found", no LLM call
       v  pass                           -> prompt (citations required)
  -> Ollama generates with [n] markers   -> mapped to real chunks only
  -> RAGResult(answer, sources, inspected)
```

- **Relevance gate:** chunks below `MIN_CHUNK_SIMILARITY` are never sent to
  the LLM as "grounded" context; if nothing passes, the answer is a
  definitive not-found instead of a confident miss.
- **Citations:** the system prompt requires one or more `[n]` markers per
  factual sentence; `_cited_sources` maps markers from the reply to the exact
  retrieved chunks (out-of-range or invented markers are dropped).
- **Retrieval inspection:** `RAGResult.inspected` always holds the full ranked
  list with similarity scores — surfaced in the UI's "Retrieval inspection"
  panel even when the answer is not found.
- **Multi-document scoping:** the Ask page passes the selected `document_ids`
  straight through to ChromaDB's `$in` filter, so answers can be restricted
  to chosen documents.

## UI (Phase 5)

```
app/main.py                       login gate + navigation (sidebar radio)
app/ui/login.py                   local login form + session user
app/ui/services.py                cached service singletons (st.cache_resource)
app/ui/dashboard.py               environment + Ollama + scoped index summary
app/ui/documents.py               upload (PDF, validates+dedupes) / list / delete
app/ui/ask.py                     grounded Q&A, doc scoping, source + inspection panels
app/ui/admin.py                   admin-only: users, workspaces, audit log
app/ui/helpers.py                 exception->message mapping (unit-tested)
```

The UI holds no business logic: pages only call service methods, and all
DB/vector/auth decisions stay in the service layer. `scripts/verify_ui.py`
runs the pages headless via Streamlit's AppTest (isolated `data/demo_ui`),
exercising login -> upload -> index -> ask -> sources end to end.

The embedding model is loaded lazily once (reused across queries) and is
configurable via `EMBEDDING_MODEL_NAME`. Retrieval is scoped-able to a set of
document IDs. Metadata kept on every chunk enables real source citations
later. Config: `.env` (+ `.env.example`), loaded by `app/core/config.py`.
Logs: `data/logs/app.log` (rotating). Ollama is orchestrated through
`app/llm/ollama_service.py` (reachable `qwen2.5:1.5b` recommended for this
machine); generation settings live in `LLM_TEMPERATURE`, `LLM_MAX_TOKENS`,
`LLM_TIMEOUT_SECONDS`.

## Auth + RBAC (Phase 7)

```
app/auth/password.py     PBKDF2-SHA256 hashing (self-describing hash string)
app/auth/repository.py   SQLite: users, workspaces, memberships, audit
app/auth/service.py      AuthService: authenticate, bootstrap admin, user/workspace admin,
                         role changes (last-admin guard), audit record/list
app/auth/access.py       AccessControl: the single UI entry point for documents —
                         visible_* (scope), ingest/delete (admin), ask (scoped, audited)
app/ui/login.py          login gate; app/ui/admin.py manages accounts/workspaces
```

Decisions and guarantees:

- **Password storage:** salted PBKDF2-SHA256 (Python stdlib, 210,000
  iterations, per-password random 16-byte salt). Plaintext is never stored or
  logged. `ADMIN_PASSWORD` in `.env` optionally sets the first-run admin
  password; if empty, a random one is generated and shown once in the UI.
- **Roles:** `admin` (manage everything) and `member` (read/query only, and
  only within assigned workspaces). Roles are set server-side; demoting the
  last admin is blocked.
- **Workspaces:** named sets of documents + member accounts. A member sees and
  can search *only* the documents in workspaces they belong to. An admin
  always sees everything.
- **Enforcement point:** all checks pass through `AccessControl` in the
  service layer. The UI never evaluates privilege itself and never accepts a
  client-supplied role. `AccessControl.ask` filters retrieval to the user's
  visible documents and records the question in the audit log; a member with
  no workspaces gets the honest not-found without any LLM call.
- **Audit log:** login (success/failure), logout, user create, role change,
  workspace create/delete, member/document assignment, document ingest/delete,
  and every question asked.
- First-run admin is bootstrapped automatically (`ADMIN_USERNAME` /
  `ADMIN_PASSWORD` from `.env`, defaults `admin` / generated).

## Evaluation (Phase 8)

```
app/eval/metrics.py   pure lexical/grounding metrics (no LLM): term coverage,
                      token F1, citation coverage/validity, retrieval recall,
                      not-found correctness
app/eval/dataset.py   tiny fixed dev corpus + gold cases (answerable + not)
app/eval/runner.py    scores each case through two callables and aggregates
scripts/evaluate.py   wires the runner to real documents + local Ollama
```

```
gold case ──> grounded RAG (retrieve -> gate -> cite)  ──> CaseResult ──> EvalReport
          └─> baseline (no context, plain chat call)   ──┘
```

- **Baseline comparison:** every question is answered twice — once through the
  grounded pipeline and once by the same model with *no* documents and no
  refusal instruction. This makes the effect of grounding visible: the
  baseline answers questions the corpus cannot support, while the grounded
  pipeline returns the honest not-found.
- **Metrics are lexical proxies** (token coverage/F1, retrieval term recall,
  citation coverage/validity, answered/refused rates) — deliberately not a
  model-as-judge and not a benchmark claim. The harness prints this caveat.
- The runner depends only on duck-typed callables, so scoring is unit-tested
  with fakes; no Ollama or embeddings are needed for the test suite.
- Everything runs in the isolated `data/demo_eval/` workspace (gitignored).