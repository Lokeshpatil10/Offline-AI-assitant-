# Private AI Knowledge Assistant

A privacy-first document question-answering system built with
Retrieval-Augmented Generation (RAG). Upload your own documents and ask
natural-language questions about them — processing, retrieval, and generation
run locally on your machine.

> **Status:** Phase 9 (Docs + finalization) — feature-complete for the planned
> scope. 190 tests across ingestion, embeddings, retrieval, RAG, UI, auth/RBAC
> and evaluation scoring, plus a headless UI end-to-end check and a
> grounded-vs-baseline evaluation harness. Local user accounts use
> PBKDF2-salted hashes with **member**/**admin** roles and **workspaces** that
> scope document visibility and Q&A access from the service layer (never the
> UI). Answers stay grounded: a similarity relevance gate produces a
> definitive "not found" instead of ungrounded text, the model cites sources
> with `[n]` markers mapped to real chunks, and every answer exposes
> retrieval-inspection data.

## Features

- **Local, private RAG** — ingestion, embedding, retrieval, and generation run
  on your machine; the only network call is to your own `localhost` Ollama.
- **Grounded answers with real citations** — sources come from actual
  retrieved chunks (document + page + similarity); invented markers are
  dropped.
- **Honest "not found"** — a cosine-similarity relevance gate prevents weak
  matches from being passed off as grounded context.
- **Retrieval inspection** — see the full ranked retrieval and which chunks
  passed the threshold, even for not-found answers.
- **Multi-document Q&A** — scope a question to selected documents.
- **Auth + RBAC** — local accounts, PBKDF2 hashing, `member`/`admin` roles,
  workspace-scoped document access enforced in the service layer, and an audit
  log.
- **Configurable model** — provider URL, model, temperature, token limit,
  chunking, top-k, and similarity threshold all come from `.env`.

## Requirements

- Python 3.10+ (tested with 3.11)
- [Ollama](https://ollama.com) (for the local LLM)

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # then edit as needed
```

### Install a local LLM (Ollama)

Install Ollama from https://ollama.com, then pull a model suitable for your
machine. On limited hardware (~8 GB RAM, no dedicated GPU) use a small model:

```sh
ollama pull qwen2.5:1.5b
```

## Run

```powershell
streamlit run app/main.py
```

At startup, the app reports whether Ollama is reachable and which models are
installed.

### Signing in (first run)

On first run the app creates an initial administrator account:

- **Username:** `ADMIN_USERNAME` from your `.env` (default `admin`).
- **Password:** `ADMIN_PASSWORD` from your `.env`, or — if left empty — a
  random password that is generated and shown once in the UI.

As admin you can create other users, assign them **member** or **admin**
roles, and manage **workspaces** (groups of documents). Members only see and
search documents in workspaces they belong to. All authorization decisions
are enforced in the service layer, and actions are recorded in an audit log.
Passwords are stored as salted PBKDF2-SHA256 hashes.

## Tests

```powershell
python -m pytest
```

## Environment check

```powershell
python scripts/check_environment.py
```

This prints Python/Git/Ollama status, installed models, and data-directory
state.

## Evaluation

```powershell
python scripts/evaluate.py
```

Builds a small dev corpus in the isolated `data/demo_eval/` workspace, asks
each gold question through the grounded pipeline and through a bare
(no-context) baseline, and prints lexical/grounding metrics for both:
answer term coverage, answer token F1, retrieval term recall, citation
coverage/validity, and the answerable/not-answerable decision rates. Raw
results are written to `data/demo_eval/results.json`.

> The dev set is tiny and the metrics are lexical proxies, so results are
> **indicative regression signals, not a benchmark**. The comparison is meant
> to show the qualitative effect of grounding (e.g. the baseline answers
> questions the documents cannot support, while the grounded pipeline refuses
> them) rather than to claim any accuracy figure.

## Project structure

```
app/
  main.py                 # Streamlit entry point (login gate + sidebar nav)
  core/                   # config, logging, Ollama check
  ingestion/              # validation, PDF loading, chunking, metadata
  documents/              # DocumentService + SQLite document records
  embeddings/             # local embedding service (all-MiniLM-L6-v2)
  vectorstore/            # ChromaDB persistence + semantic search
  retrieval/              # semantic top-k retriever
  llm/                    # Ollama client + grounded prompt templates
  rag/                    # RAG pipeline (retrieve -> ground -> answer)
  auth/                   # RBAC: hashing, users, roles, workspaces, audit
  eval/                   # evaluation metrics + scoring (grounded vs baseline)
  ui/                     # Streamlit pages + cached services
scripts/
  demo_ingest.py          # end-to-end ingestion demo
  demo_retrieve.py        # embed + index + retrieve demo
  demo_rag.py             # full RAG Q&A demo (needs Ollama running)
  evaluate.py             # grounded vs. baseline evaluation harness (needs Ollama)
  verify_ui.py            # headless UI E2E check (AppTest, incl. login)
  capture_screenshots.py  # real UI screenshots via Playwright + Edge (needs Ollama)
  check_environment.py    # environment helper
tests/                    # pytest suite
data/                     # generated runtime data (documents, chroma, logs, dbs)
docs/                     # design docs
```

See `AGENTS.md` for the phased development plan and engineering rules.

## Documentation

- `docs/architecture.md` — component/layer diagrams and per-phase design.
- `docs/user-guide.md` — install, sign in, roles, workspaces, Q&A, admin.
- `docs/evaluation.md` — evaluation methodology, metrics, results, caveats.
- `docs/project-report.md` — full project report (objective → limitations).
- `docs/presentation.md` — slide outline, demo script, and anticipated Q&A.
- `docs/screenshots/` — real UI screenshots and how to regenerate them.

## Screenshots

| | |
|---|---|
| ![Sign in](docs/screenshots/01-login.png) | ![Dashboard](docs/screenshots/02-dashboard.png) |
| ![Grounded answer](docs/screenshots/04-ask-answer.png) | ![Retrieval inspection](docs/screenshots/06-retrieval-inspection.png) |
| ![Not found](docs/screenshots/07-not-found.png) | ![Audit log](docs/screenshots/10-audit-log.png) |

See `docs/screenshots/` for the full set (documents, sources, admin users,
and workspaces).

## Limitations

- PDFs only; image-only/scanned PDFs without a text layer are rejected.
- Answer quality and citation adherence depend on the local model; smaller
  models follow the citation instruction less consistently.
- The evaluation dev set is small and its metrics are lexical proxies — no
  accuracy guarantee is claimed, and "not found" behaviour should still be
  spot-checked on your own documents.
- Sessions are per-browser and ephemeral; there is no password-reset flow.

## Privacy notes

Document content, embeddings, and answers stay on this machine. The only
outbound network access is (1) installing Python packages, (2) the one-time
download of the embedding model from Hugging Face, and (3) pulling an Ollama
model. No telemetry or external AI APIs are used.