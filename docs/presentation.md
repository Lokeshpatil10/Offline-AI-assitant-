# Presentation outline

A concise, slide-by-slide outline for presenting the Private AI Knowledge
Assistant, with talking points and a live-demo script. Suggested length:
12–15 minutes plus questions.

## Slide 1 — Title

- **Private AI Knowledge Assistant**
- A local, privacy-first RAG document Q&A system
- Your name / course / date

> Say: "A question-answering tool for your own documents that runs entirely on
> one machine — no cloud AI, no data leaving the computer."

## Slide 2 — Problem

- Teams and individuals have too many PDFs to search by hand.
- Cloud AI assistants are convenient but send your documents to a third party.
- General chatbots answer from memory and happily invent facts.
- Two goals: **keep data local** and **ground answers in the actual documents**.

## Slide 3 — Approach (RAG in one picture)

- Retrieval-Augmented Generation: *find* relevant passages, then *answer only
  from them*.
- Pipeline: upload → extract text → chunk → embed → store in a vector DB →
  retrieve top matches → prompt a local LLM → answer **with citations**.
- Local stack: Sentence Transformers + ChromaDB + Ollama.

## Slide 4 — Architecture

- Show `docs/architecture.md` component diagram.
- Layers: Streamlit UI → service layer → ingestion / query pipeline →
  embeddings → ChromaDB → retriever → prompts → Ollama.
- Two SQLite stores: `app.db` (documents), `auth.db` (users, workspaces,
  audit).

## Slide 5 — Grounding, honestly

- **Relevance gate:** chunks below a similarity threshold are never presented
  as ground truth; if none pass, the app says "couldn't find".
- **Real citations:** `[n]` markers map to actual retrieved chunks (document +
  page); invented markers are dropped.
- **Retrieval inspection:** the user can see the full ranked list and what
  passed.
- "We do not claim zero hallucinations. We reduce unsupported answers and make
  answers verifiable."

## Slide 6 — Privacy and security

- No external AI APIs, no telemetry; only loopback to `localhost` Ollama.
- Accounts with PBKDF2-SHA256 salted hashes; `member`/`admin` roles; **document
  access scoped by workspace** and enforced in the service layer.
- Audit log of logins, admin changes, document actions, and questions.
- Documented internet-only steps: package install and one-time model download.

## Slide 7 — Engineering discipline

- Built in **9 phases**, each ending with tests + manual verification before
  moving on.
- **190 automated tests** (PyTest) across ingestion, retrieval, RAG, auth, UI,
  and evaluation.
- Headless UI end-to-end check (Streamlit AppTest): login → upload → ask →
  sources.

## Slide 8 — Evaluation

- `scripts/evaluate.py`: same questions answered by grounded RAG vs. an
  ungrounded baseline (no documents).
- Representative run (`qwen2.5:1.5b`): grounded **refused both unanswerable
  questions** and matched reference facts better; the baseline **answered
  both** — including a speculative Wi-Fi-password reply.
- Caveat: small dev set, lexical metrics — indicative, not a benchmark.

## Slide 9 — Live demo

1. Sign in as admin.
2. Upload a PDF with a clear fact.
3. Ask a question → show the answer, **Sources**, and **Retrieval
   inspection**.
4. Ask something not in the document → show the honest "not found".
5. Switch to a member account in a workspace to show scoped access.

## Slide 10 — Limitations and future work

- PDFs only; no OCR for scanned pages.
- Answer/citation quality depends on the local model.
- Next: more formats + OCR, reranking/query rewriting, larger human-verified
  evaluation, password reset and at-rest encryption.

## Slide 11 — Conclusion

- A working, phased, tested, local RAG system with verifiable citations and
  service-layer access control.
- Reproducible: `pip install -r requirements.txt`, `streamlit run app/main.py`,
  `python -m pytest`, `python scripts/evaluate.py`.

## Likely questions (and honest answers)

- *"Does it hallucinate?"* — Much less on in-document questions because of the
  relevance gate and grounded prompting; we do not claim zero. Sources let you
  verify.
- *"Why not use OpenAI?"* — Privacy is the point: documents never leave the
  machine. The model is configurable if you want a different local model.
- *"How is access controlled?"* — Roles and workspace membership are checked
  in `AccessControl` in the service layer; the UI cannot grant access, and the
  backend never trusts a client-supplied role.
- *"How do you know retrieval works?"* — Retrieval inspection shows ranked
  chunks with similarity scores and the threshold decision.
- *"Can it handle large documents?"* — Chunking is configurable
  (`CHUNK_SIZE`/`CHUNK_OVERLAP`); retrieval is top-k over the vector store.
