# Evaluation

`scripts/evaluate.py` is a small, repeatable harness that compares **grounded**
RAG answers against an **ungrounded baseline**. It is a regression signal, not
a benchmark: the dev set is tiny and the metrics are lexical proxies.

## What it does

1. Builds a fixed dev corpus in the isolated `data/demo_eval/` workspace
   (never touches real data).
2. Answers each gold question **twice**:
   - **Grounded:** through `RAGPipeline` (retrieve → relevance gate → cite).
   - **Baseline:** the same model with *no documents* and no refusal
     instruction (a plain chat call).
3. Scores both and writes raw results to `data/demo_eval/results.json`.

### Dev set

Two synthetic documents and six questions (four answerable, two not).

| Document | Facts |
|----------|-------|
| `hr_policy.pdf` | remote work = two days/week; annual leave credited start of year; expenses reimbursed within 30 days |
| `astronomy.pdf` | neutron stars are collapsed cores of massive stars; telescope calibrated against the southern sky |

Not-answerable questions: the office Wi-Fi password, and the telescope's cost.

## Metrics (all lexical, no model-as-judge)

| Metric | Meaning | Direction |
|--------|---------|-----------|
| Answered (answerable) | share of answerable questions the system answered | higher better |
| Refused (unanswerable) | share of unanswerable questions correctly refused | higher better |
| Retrieval term recall | share of expected reference terms present in retrieved chunks | higher better |
| Answer term coverage | share of expected reference terms present in the answer | higher better |
| Answer token F1 | token-set F1 between answer and reference | higher better |
| Citation coverage | share of substantive sentences carrying a `[n]` marker | higher better |
| Citation validity | share of `[n]` markers that point at a real source | higher better |

Marker-only fragments written just after a sentence terminator
("... year. [1]") are reattached to that sentence before scoring.

## Representative result

One run on this machine with `qwen2.5:1.5b`:

| | Grounded RAG | Baseline (no context) |
|---|---|---|
| Answered answerable | 1.00 | 1.00 |
| Refused unanswerable | **1.00** | **0.00** (answered both) |
| Retrieval term recall | 1.00 | — |
| Answer term coverage | 1.00 | 0.58 |
| Answer token F1 | 0.86 | 0.33 |
| Citation coverage / validity | 0.50 / 0.50 | — |

What this illustrates qualitatively:

- The **baseline answers questions the documents cannot support** — e.g. it
  produced a speculative Wi-Fi-password response — while the grounded pipeline
  returned the documented not-found.
- On questions the corpus *can* answer, grounded answers matched the reference
  facts more closely (higher term coverage and token F1) than the baseline.
- Citation adherence is **model-dependent**: the 1.5b model emitted `[n]`
  markers on only some answers. The pipeline degrades safely (it attaches the
  actual retrieved chunks as sources when no markers are present), so an
  uncited answer is still inspectable.

## Limits and honest caveats

- The dev set is tiny and synthetic; scores are **indicative, not a
  benchmark**, and vary between runs.
- Metrics are **lexical** — they reward wording overlap, not correctness.
- No claim of "zero hallucinations" or a specific accuracy figure is made.
  Grounding reduces unsupported answers; verification against the cited
  sources remains necessary.

## Running it

```powershell
python scripts/evaluate.py
```

Requires a running Ollama server with a local model installed.
