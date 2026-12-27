Document Search Engine — Complete Project Context
What this project is
A local-first, privacy-focused document question-answering system built on Retrieval-Augmented Generation (RAG). You upload your own PDFs, and ask natural-language questions about them. The system:
1. Extracts and chunks the PDF text
2. Embeds chunks into vectors and stores them in a local vector database
3. Retrieves the most semantically similar chunks for a question
4. Feeds only relevant chunks to a local LLM (Ollama) to generate a grounded answer with real citations
5. Says "I couldn't find this information in the uploaded documents" when the documents don't support an answer
Everything runs on the user's machine. The only network call is to localhost Ollama. No external AI APIs or telemetry.
Technology Stack
Layer	Technology
UI	Streamlit (app/main.py, app/ui/)
PDF text extraction	pypdf
Embeddings	sentence-transformers (all-MiniLM-L6-v2, 384-dim)
Vector store	ChromaDB (persistent, cosine space, HNSW index)
LLM runtime	Ollama (local HTTP API, default qwen2.5:1.5b recommended, model configurable)
App metadata	SQLite (data/app.db — document records)
Auth / RBAC data	SQLite (data/auth.db — users, workspaces, memberships, audit)
Config	.env + python-dotenv, centralized in app/core/config.py
HTTP client	requests
Password hashing	Python stdlib hashlib.pbkdf2_hmac (PBKDF2-HMAC-SHA256)
Testing	pytest (~190 tests listed in README)
Dev tooling	reportlab (sample PDFs), playwright + system Edge (UI screenshots), streamlit.testing.AppTest (headless E2E)
Architecture & Data Flow
UI (Streamlit)
  → AccessControl (service layer: auth/role/workspace checks)
      → Ingestion (validate → parse → chunk → metadata)
      → DocumentService (dedupe → persist → embed → index)
      → EmbeddingService (SentenceTransformer)
      → ChromaDB (vector storage + cosine search)
      → Retriever (top-k semantic search)
      → Prompt builder (grounded system/user prompt)
      → OllamaService (local LLM chat)
      → RAGPipeline (relevance gate → answer → real citations)
  → AuthService (users, roles, workspaces, audit)
Ingestion pipeline: PDF → validate (extension, %PDF- header, size ≤ 50 MB) → SHA-256 hash duplicate check → extract text per page → chunk (500 chars, 50 overlap) → store file copy as data/documents/<uuid>.pdf → persist record in SQLite → embed & add to ChromaDB.
Query pipeline: Question → embed query → ChromaDB top-k search (cosine distance) → convert to similarity (1 − distance) → filter by MIN_CHUNK_SIMILARITY (default 0.35) → build numbered context prompt → Ollama generation → map [n] citation markers to real retrieved chunks → return RAGResult(answer, sources, found, inspected).
Features Implemented (all 9 phases complete)
- Document ingestion: PDF upload, validation, duplicate detection via SHA-256, per-page text extraction, overlapping chunking, safe UUID storage.
- Semantic search: local all-MiniLM-L6-v2 embeddings + persistent ChromaDB cosine similarity search, configurable top-k, document-scoped filtering.
- Grounded RAG Q&A: context-only prompting, relevance gate, honest "not found", real citations (document + page + similarity), invented/out-of-range citation markers dropped.
- Multi-document Q&A: scope a question to selected documents.
- Retrieval inspection: full ranked retrieval with similarity scores and pass/fail threshold shown, even for "not found" answers.
- Document management UI: upload/list/delete (admin only), dashboard with environment/Ollama/storage status.
- Auth + RBAC: local accounts, PBKDF2-SHA256 passwords (210,000 iterations, 16-byte random salt, constant-time verify), admin/member roles, last-admin demotion guard, first-run admin bootstrap.
- Workspaces: admin-managed groups of documents; members can only see/search documents in workspaces they belong to. All authorization is enforced in the service layer (AccessControl), not the UI.
- Audit log: login success/failure, logout, user create, role change, workspace create/delete, member/document assignment, ingest/delete, every question asked.
- Evaluation harness: grounded pipeline vs. no-context baseline on a small dev corpus with lexical metrics.
- Docs & screenshots: architecture diagrams, user guide, project report, presentation outline, real Playwright screenshots.
Algorithms & Techniques Used
 1. Vector embeddings + cosine similarity retrieval
- all-MiniLM-L6-v2 generates 384-dim sentence embeddings.
- ChromaDB uses an HNSW index with cosine space; results ranked by cosine distance (converted to similarity = 1 − distance).
 2. Fixed-size overlapping text chunking
- Character-based sliding window: chunk_size = 500, chunk_overlap = 50, step = chunk_size − chunk_overlap.
- Chunks never cross page boundaries, preserving accurate page metadata.
 3. SHA-256 content hashing for deduplication
- Full-file hash checked against the document registry before ingestion.
 4. Semantic relevance gate (thresholding)
- Chunks below MIN_CHUNK_SIMILARITY (0.35) are excluded from LLM context; if none pass, the system returns "not found" without calling the LLM.
 5. Grounded prompt engineering + citation mapping
- System prompt forces context-only answers and [n] per-sentence citations.
- Regex extracts [n] markers and maps them back to the actual retrieved chunk list; hallucinated markers are ignored.
 6. Not-found detection
- Rule-based detection of explicit refusal phrasings ("couldn't find" / "could not find") signals found=False and drops sources.
 7. PBKDF2-HMAC-SHA256 password hashing
- 210,000 iterations, per-user random salt, hmac.compare_digest constant-time comparison, self-describing stored hash format.
 8. Role/workspace-based access control
- Admin sees everything; member sees union of documents in their workspaces.
- Retrieval filtered with ChromaDB metadata where clauses (document_id $in visible_ids).
 9. Evaluation metrics (lexical proxies, no LLM judge)
- Token-set F1, term coverage, retrieval keyword recall, citation validity, sentence citation coverage, not-found correctness, found/refusal rates, baseline-vs-grounded comparison.
10. Curated/fallback model selection
- Ollama model resolution priority: configured .env model → preferred-model list → first installed available model.
Key Modules
Path	Purpose
app/core/config.py	Centralized env-driven settings, paths, thresholds
app/core/ollama_check.py	Ollama reachability, model listing, model resolution
app/core/logging_config.py	Rotating file logs (data/logs/app.log)
app/ingestion/	PDF validation, page loading, chunking, errors
app/documents/	DocumentService + SQLite repository
app/embeddings/	Lazy-loaded SentenceTransformer wrapper
app/vectorstore/	ChromaDB persistence/query/delete
app/retrieval/	Top-k retriever
app/llm/	Ollama HTTP client + prompt templates
app/rag/	RAG pipeline, relevance gate, citations
app/auth/	Password hashing, SQLite auth repo, AuthService, AccessControl, exceptions
app/eval/	Metrics, dev dataset, evaluation runner
app/ui/	Login, dashboard, documents, ask, admin, cached services
scripts/	Environment check, demos, evaluation, UI verification, screenshots, diagram generation, admin password reset
tests/	190-test pytest suite
docs/	Architecture, user guide, evaluation, report, presentation, screenshots
Security & Privacy Guarantees
- Document content, embeddings, and answers remain local; only outbound calls are package installs, one-time model download, and localhost Ollama.
- Role and workspace permission checks live in AccessControl/AuthService, never trusted from UI/session input.
- Plaintext passwords are never stored or logged.
- Duplicate documents are rejected by content hash.
- Scanned/image-only PDFs without a text layer are rejected with a clear message.
- Raw stack traces are not shown to users; technical details go to logs.
Verification & Evaluation
- python -m pytest — unit/integration tests across ingestion, embeddings, retrieval, RAG, UI helpers, auth, and evaluation.
- python scripts/verify_ui.py — headless Streamlit AppTest end-to-end flow.
- python scripts/evaluate.py — grounded vs. baseline evaluation, writes data/demo_eval/results.json; requires Ollama.
- python scripts/check_environment.py — Python/Git/Ollama/data-directory diagnostics.
Note: I noticed the default python in this shell is Python 3.9, and the project requires Python 3.10+ (reportlab raised an import error for 3.9 during test collection, so 2 test modules errored out). Use a Python 3.10+ environment/venv to run the full suite.
Known Limitations
- PDFs only; no OCR for scanned PDFs.
- Answer quality and citation adherence depend on the local LLM.
- Evaluation dev set is tiny and metrics are lexical proxies — indicative, not a benchmark.
- Sessions are per-browser and ephemeral; no password-reset flow (there's an offline admin password reset script).