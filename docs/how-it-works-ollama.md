# How the project uses Ollama

Ollama is the **local large-language-model server** that produces the actual
answers. The app never talks to any external AI API; it only talks to the
user's own Ollama instance over `http://localhost:11434`. This document walks
through exactly how that integration works, file by file.

## 1. Configuration (`.env` / `app/core/config.py`)

Relevant settings:

| Setting | Default | Meaning |
| --- | --- | --- |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Where the app expects Ollama |
| `OLLAMA_MODEL` | *(empty)* | Model name; empty = auto-detect |
| `LLM_TEMPERATURE` | `0.1` | Sampling temperature for answers |
| `LLM_MAX_TOKENS` | `512` | `num_predict` sent to Ollama |
| `LLM_TIMEOUT_SECONDS` | `120` | HTTP request timeout for generation |

`OLLAMA_MODEL` is deliberately **not hard-coded**. When empty, the model is
auto-detected from the models actually installed on the local Ollama server
(see below). Provider/model stays configurable per project rules.

## 2. Detecting Ollama and picking a model (`app/core/ollama_check.py`)

- `ollama_is_running(base_url)` — `GET /api/version`, returns bool.
- `list_available_models(base_url)` — `GET /api/tags`, returns the installed
  model names.
- `pick_recommended_model(available)` — prefers a light model for a modest
  machine from `PREFERRED_MODELS` (currently `qwen2.5:1.5b` first), falling
  back to the first installed model.
- `resolve_model(base_url, configured, available)` — resolution priority:
  **configured `.env` model** → **recommended installed model** → **first
  available**. Returns `""` if Ollama has no usable model.

This same check powers the Dashboard status and `scripts/check_environment.py`.

## 3. The HTTP client (`app/llm/ollama_service.py`)

`OllamaService` is a thin wrapper around Ollama's REST API:

- `is_running()` → `GET {base_url}/api/version` (5 s timeout).
- `list_models()` → `GET {base_url}/api/tags`.
- `chat(messages, temperature, max_tokens)` → `POST {base_url}/api/chat` with:

```json
{
  "model": "qwen2.5:1.5b",
  "messages": [
    {"role": "system", "content": "<SYSTEM_PROMPT>"},
    {"role": "user", "content": "<context + question>"}
  ],
  "stream": false,
  "options": {"temperature": 0.1, "num_predict": 512}
}
```

- A non-streaming, single chat round-trip; the assistant's `message.content`
  is returned (stripped).
- Errors are raised as typed exceptions:
  - `OllamaUnavailableError` — server down/unreachable.
  - `OllamaModelNotFoundError` — server up but model not installed.
  - `OllamaError` — model not configured, non-JSON reply, or empty reply.
- `OllamaService` construction is cheap; no network happens until a method is
  called. The UI builds one per request via `app/ui/services.py` and caches the
  embedding model separately.

## 4. Prompt engineering for grounded answers (`app/llm/prompts.py`)

`SYSTEM_PROMPT` instructs the model to:

- Answer **only** from the provided document context.
- Reply `"I couldn't find this information in the uploaded documents."` when
  the context does not contain the answer.
- Never invent facts, names, numbers, or page references.
- Cite every factual sentence with the marker `[n]` shown in the context.

`format_context(chunks)` renders each retrieved chunk as
`[n] (document - page P) <text>`, and `build_user_prompt(question, chunks)`
places that context above the question.

## 5. When Ollama is actually called (`app/rag/pipeline.py`)

`RAGPipeline.answer(question)`:

1. **Retrieve** top-k chunks in ChromaDB (`app/retrieval/retriever.py`).
2. **Relevance gate** — chunks scoring below `MIN_CHUNK_SIMILARITY` (default
   `0.35`) are dropped. If *nothing* passes, the pipeline returns the honest
   "not found" **without any LLM call**. This is the anti-hallucination rule: a
   weak retrieval never reaches the model.
3. **Build the prompt** with `build_user_prompt`.
4. **Call `OllamaService.chat(...)`** with the SYSTEM_PROMPT + user prompt,
   using the configured `temperature` and `max_tokens`.
5. **Assemble the result**: if the model's reply itself says it couldn't find
   the info (`_hints_not_found`), the result is marked `found=False` with no
   sources. Otherwise `[n]` citation markers in the reply are mapped back to
   the **actual retrieved chunks** (`_cited_sources`) so the sources panel
   shows real document names, page numbers, and similarity scores — never
   fabricated references.

Grounding rules live in the pipeline, so the UI never evaluates them: the Ask
page only renders `RAGResult` (answer, sources, and retrieval-inspection list).

## 6. Privacy and scope notes

- **Local only.** The only network access is to the user's own
  `localhost:11434`. No document content or questions are sent to external
  services. (Model downloads happen once via `ollama pull ...` — an
  internet-only step documented in the README.)
- **Not a guarantee.** The design *minimizes* unsupported answers through
  grounding (gate + citation mapping + not-found handling) rather than
  claiming "zero hallucinations".
- **Configurable model.** Model name, temperature, and token budget are all
  `.env`-driven; nothing is bound to one model.
- **Audited.** Every question asked is recorded in the audit log
  (`app/auth/service.py`), and member access is scoped to their workspaces
  before the pipeline runs (`app/auth/access.py`).

## 7. Reference files

| Concern | File |
| --- | --- |
| Settings | `app/core/config.py` |
| Model auto-detect / health check | `app/core/ollama_check.py` |
| HTTP client | `app/llm/ollama_service.py` |
| Prompt builder | `app/llm/prompts.py` |
| Retrieval + gating + citation mapping | `app/rag/pipeline.py`, `app/retrieval/retriever.py` |
| Service wiring | `app/ui/services.py` |
| Environment check CLI | `scripts/check_environment.py` |
| Evaluation (grounded vs baseline) | `scripts/evaluate.py` |