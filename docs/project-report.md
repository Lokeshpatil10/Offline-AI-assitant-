# Project report — Private AI Knowledge Assistant

## 1. Objective

Build a privacy-first document question-answering system using
Retrieval-Augmented Generation. Users upload their own PDFs and ask
natural-language questions; ingestion, retrieval, and answer generation all
run on the local machine, with citations back to the real source chunks and an
explicit "not found" when the documents do not contain the answer.

## 2. Requirements and constraints (from AGENTS.md)

- **Local-first.** No external AI APIs; document content never leaves the
  machine. The only network use is the user's own `localhost` Ollama server
  and one-time downloads (Python packages, the embedding model, an Ollama
  model).
- **Grounded, honest answers.** Real citations only; a definitive not-found
  instead of invented answers; no "zero hallucinations" claims.
- **Configurable model.** Provider/model, generation options, chunking, and
  retrieval are all configuration, not hard-coded.
- **Authorization in the service layer.** Roles and workspaces are enforced
  in code, never trusted from the client or merely hidden in the UI.
- **Phased delivery** with a gate (test, verify, report, wait) between phases.
- **No fake implementations.** Unfinished work is marked, not simulated.

## 3. Technology

| Concern | Choice |
|---------|--------|
| UI | Streamlit |
| PDF text | pypdf |
| Chunking | custom (size + overlap, page-aware) |
| Embeddings | Sentence Transformers `all-MiniLM-L6-v2` (local) |
| Vector store | ChromaDB (cosine, persisted) |
| LLM | Ollama (configurable; `qwen2.5:1.5b` used here) |
| App data | SQLite (`app.db`, `auth.db`) |
| Auth | stdlib PBKDF2-SHA256 hashing |
| Tests | pytest (190 tests) |

## 4. Architecture

See `docs/architecture.md` for the component and layer diagrams. In brief:

```
UI (Streamlit) → service layer → ingestion | query pipeline
               → embeddings → ChromaDB → retriever → prompts
               → Ollama (local) → grounded answer + real sources
```

Key modules:

- `app/ingestion/` — validation, page-aware PDF loading, chunking, metadata.
- `app/documents/` — `DocumentService` + SQLite document registry.
- `app/embeddings/`, `app/vectorstore/`, `app/retrieval/` — local embedding,
  ChromaDB persistence, semantic top-k retrieval.
- `app/llm/` — Ollama client + grounded prompt templates.
- `app/rag/` — pipeline: retrieve → relevance gate → prompt → grounded answer
  with citation mapping and retrieval inspection.
- `app/auth/` — password hashing, users, roles, workspaces, document scoping,
  audit log.
- `app/eval/` — pure metrics + grounded-vs-baseline scoring.
- `app/ui/` — Streamlit pages (login, Dashboard, Documents, Ask, Admin).

## 5. Phased implementation

| Phase | Delivered |
|-------|-----------|
| 1 | Repo layout, venv, config (`.env`), logging, Streamlit skeleton, Ollama check |
| 2 | PDF ingestion: validation, page-aware extraction, chunking, duplicate detection |
| 3 | Local embeddings + ChromaDB indexing + semantic retrieval |
| 4 | RAG + Ollama: prompts, context injection, insufficient-context handling |
| 5 | UI: document management, Q&A, sources, status |
| 6 | Advanced RAG: relevance gate, `[n]` citation mapping, retrieval inspection, doc scoping |
| 7 | Auth + RBAC: PBKDF2 hashing, roles, workspaces, service-layer authorization, audit |
| 8 | Testing + evaluation: baseline comparison and lexical/grounding metrics |
| 9 | Docs + finalization: architecture/user/evaluation docs, presentation outline, real screenshots, this report |

## 6. Key design decisions

- **Page-aware chunk metadata** is stored on every chunk, enabling real
  citations (document name + page) with no fabrication.
- **Similarity relevance gate** (`MIN_CHUNK_SIMILARITY`, default 0.35): chunks
  below the threshold are never presented as grounded context; if none pass,
  the system returns not-found without calling the LLM. This directly targets
  unsupported answers.
- **Citation mapping**: `[n]` markers in the model's reply are mapped back to
  the exact retrieved chunks; out-of-range/invented markers are dropped. When
  the model omits markers entirely, the app attaches the real retrieved
  chunks so the answer stays verifiable.
- **Retrieval inspection** exposes the full ranked list with similarity
  scores, even for not-found results — the user sees *why*.
- **Service-layer authorization**: the UI calls one `AccessControl` object;
  workspace scoping and admin checks live there. A member with no workspaces
  receives not-found without any LLM call.
- **Configurable everything** via `.env`; provider/model is never fixed in
  code.
- **Isolated demo workspaces** (`data/demo/`, `data/demo_ui/`,
  `data/demo_eval/`) keep tests and demos from polluting real data.

## 7. Testing

`python -m pytest` — **190 tests, all passing**, covering: config/logging,
ingestion/validation/chunking, duplicate handling, embeddings, ChromaDB
retrieval, prompt building, the Ollama client, the RAG pipeline (grounding,
relevance gate, citation mapping, scoping), UI helpers, auth (hashing, users,
roles, last-admin guard, workspaces, audit, access control), and evaluation
metrics/scoring. UI behaviour is additionally exercised headlessly via
Streamlit's AppTest (`scripts/verify_ui.py`, login → upload → ask → sources).

## 8. Evaluation summary

`scripts/evaluate.py` compares grounded answers against an ungrounded baseline
over a small dev set. In a representative run with `qwen2.5:1.5b`:

- Grounded: answered all answerable questions, **refused both unanswerable
  questions**, retrieval term recall 1.00, answer term coverage 1.00, token F1
  0.86.
- Baseline (no documents): answered **both** unanswerable questions (including
  a speculative Wi-Fi-password reply), term coverage 0.58, token F1 0.33.

See `docs/evaluation.md` for metrics, methodology, and caveats. Results are
indicative regression signals, not a benchmark.

## 9. Limitations

- PDFs only; image-only/scanned PDFs without a text layer are rejected.
- Answer quality and citation adherence depend on the local model; small
  models are less consistent about emitting `[n]` markers.
- The evaluation dev set is tiny and its metrics are lexical proxies.
- Sessions are per-browser and ephemeral; there is no password-reset or
  account-lockout flow.
- No claim of "zero hallucinations" or a guaranteed accuracy level is made.

## 10. Future work

- More document formats (DOCX, TXT, HTML) and OCR-for-scanned-PDF support.
- Reranking and query rewriting to improve retrieval on harder questions.
- A larger, human-verified evaluation set and additional grounding metrics.
- Deployment hardening: persistent sessions, password policy/reset, optional
  encryption at rest for data directories.

## 11. How to run

```powershell
pip install -r requirements.txt
copy .env.example .env
ollama pull qwen2.5:1.5b
streamlit run app/main.py        # app
python -m pytest                 # tests
python scripts/evaluate.py       # evaluation (needs Ollama)
```

## 12. License

Released under the MIT License — see `LICENSE`.
