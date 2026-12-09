# AGENTS.md — Private AI Knowledge Assistant (RAG Project)

This file records the important project rules. Any coding agent (including future sessions) must follow them.

## 1. Project

AI-powered document search engine using Retri`eval-Augmented Generation (RAG).
Product name: **Private AI Knowledge Assistant**
Stack: Python 3.x, Streamlit, ChromaDB, Sentence Transformers (`all-MiniLM-L6-v2`), Ollama (configurable local LLM), SQLite (app data), pytest.

## 2. Development approach (CRITICAL)

- Work in phases. **Never** implement the entire project in one giant step.
- After each phase: run tests, run the app, verify manually, check regressions, report what was done, then **STOP and WAIT for user confirmation** before the next phase (Phase Gate Rule).
- Do not silently make major architectural decisions. Explain options and recommend one when there are reasonable alternatives.
- Inspect existing files before modifying. Reuse working code. Keep changes focused.

## 3. Non-negotiable engineering rules

- **No fake implementations.** Never hard-code AI answers, fake citations, fake retrieval, fake auth, or placeholder responses presented as finished work. Mark incomplete work explicitly.
- **No unsupported claims.** Never claim "zero hallucinations", "100% secure", "perfect accuracy", etc. Use defensible wording ("designed for local processing", "minimizes unsupported answers through grounding").
- **Local-first privacy first.** No external AI APIs (OpenAI/Gemini/etc.). No telemetry sending document content externally. Document any internet-only steps (install, model download).
- **Don't hard-code the system to one model.** Model provider/model must stay configurable.
- **Citations must be real.** Based on actual retrieved metadata. Never fabricate page numbers or source names.
- **Handle "not found".** The system must say clearly when info isn't in the documents rather than inventing an answer.
- **Authorization in the service layer**, not just hidden UI buttons. Never trust client-supplied roles.
- **Never commit secrets.** No `.env`, passwords, DB files, venvs, model files, or large generated data in git.
- **Centralize configuration.** No scattered magic numbers. `.env` + `.env.example` for environment-specific values.

## 4. Architecture layers

UI (Streamlit) → application/service layer → ingestion | query pipeline → embedding model → ChromaDB → retriever → prompt builder → Ollama (local LLM) → grounded answer + sources.

Keep vector store, DB, auth, and UI logic separated. See `docs/architecture.md` and the project README.

## 5. Code style

- Python: follow existing file conventions; clean, modular, typed where practical.
- No unnecessary comments in code unless needed.
- Error handling: graceful messages to users; technical details to logs; never dump raw stack traces to normal users.
- Every component that has logic must be testable with pytest.

## 6. Commands

- Install: `pip install -r requirements.txt`
- Test: `python -m pytest`
- Run app: `streamlit run app/main.py`
- Environment check: `python scripts/check_environment.py`
- Evaluation: `python scripts/evaluate.py` (needs Ollama running)

## 7. Phase map

1. Project setup (repo, venv, config, logging, Streamlit skeleton, Ollama check) — DONE
2. Document ingestion (PDF, validation, chunking, duplicates) — DONE
3. Embeddings + ChromaDB (indexing, semantic retrieval) — DONE
4. RAG + Ollama (prompts, context injection, insufficient-context handling) — DONE
5. UI (document management, Q&A, sources, status) — DONE
6. Advanced RAG (multi-doc, citations, retrieval inspection) — DONE
7. Auth + RBAC (users, PBKDF2 hashing, roles, workspaces, document scoping, audit) — DONE
8. Testing + evaluation (baseline comparison, metrics) — DONE
9. Docs + finalization (README, diagrams, screenshots, report) — DONE

All planned phases are complete. Real UI screenshots live in
`docs/screenshots/` and are regenerated with `scripts/capture_screenshots.py`
(Playwright + system Edge); no fabricated UI images are included. The
presentation outline is in `docs/presentation.md`; the project is MIT licensed
(`LICENSE`).
