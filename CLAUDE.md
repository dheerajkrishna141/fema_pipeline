# FEMA Pipeline — Claude Code Guidelines

## Project Overview

A multi-stage Python pipeline for processing FEMA regulatory PDF documents to identify chunks that exhibit vulnerability classes relevant to AI-in-Government research. The pipeline is designed to be modular, resumable, and model-agnostic.

### Pipeline Stages
1. **Chunking** — Extract text from PDFs and split into 512-token overlapping chunks with metadata
2. **LLM Triage** — Async binary classification to discard irrelevant chunks (index, preface, TOC, etc.)
3. **NLP Engine** — Syntactic scoring for 4 vulnerability classes (triage-relevant chunks only)
4. **LLM Classification** *(future)* — Semantic classification for remaining 2 vulnerability classes

### Six Vulnerability Classes
1. Conditionality collapse
2. Jurisdiction misattribution
3. Temporal and state-dependent reasoning failure
4. Cross-reference overconfidence
5. Deontic language softening
6. Hallucination under specificity pressure

---

## Code Principles

### Single Responsibility Principle (SRP)
Every module, class, and function must do exactly one thing. If you can describe what a function does with "and", it needs to be split.

- `pdf_extractor.py` extracts text from PDFs — nothing else
- `text_splitter.py` splits text into chunks — nothing else
- `triage_classifier.py` parses LLM responses — nothing else

### Service Layer Design
Strictly separate concerns across three layers:

```
CLI layer          → parses args, calls service, prints result — no business logic
Service layer      → orchestrates repositories and domain logic — no SQL, no I/O
Repository layer   → all SQL lives here, returns typed models — no business logic
```

Never put SQL outside a repository file. Never put business logic in CLI commands.

### Repository Pattern
All database access is encapsulated in repository files under `fema_pipeline/db/`. No other module ever writes raw SQL.

Each repository exposes a narrow, typed interface:
- Functions take a `sqlite3.Connection` as their first argument
- Functions return typed dataclasses or primitives — never raw `sqlite3.Row` objects outside the repository

### Higher-Order Functions
Use higher-order functions to inject dependencies and keep modules independently testable.

Example: `text_splitter.split_page_text` receives `count_tokens: Callable[[str], int]` as a parameter rather than importing `token_counter` directly. This makes unit testing trivial without a live tiktoken encoder.

Apply the same pattern anywhere a function would otherwise import a concrete implementation that could vary or be mocked.

### Type Hints
All function signatures must have full type hints. Use `from __future__ import annotations` where needed. No `Any` unless absolutely unavoidable and documented with a comment explaining why.

### No Comments for Obvious Code
Do not add comments explaining what the code does. Only comment when the WHY is non-obvious: a hidden constraint, a workaround, an invariant that would surprise a reader. Well-named identifiers are the documentation.

### No Dead Code
No commented-out code, no `TODO` placeholders, no unused imports, no `pass` in non-empty classes.

---

## Architecture

### Directory Structure
```
fema_pipeline/
├── pyproject.toml
├── config.yaml
├── .env                    # gitignored — API keys only
├── .env.example            # committed — placeholder values
├── CLAUDE.md
├── data/
│   ├── input/              # PDF source documents
│   └── pipeline.db         # SQLite database (gitignored)
├── fema_pipeline/          # installable package
│   ├── config.py           # loads config.yaml + .env → PipelineConfig
│   ├── models.py           # shared dataclasses: Chunk, TriageResult, PipelineConfig
│   ├── db/
│   │   ├── connection.py   # opens sqlite3.Connection (WAL mode, row_factory)
│   │   ├── migrations.py   # CREATE TABLE IF NOT EXISTS DDL
│   │   ├── chunk_repository.py
│   │   └── triage_repository.py
│   ├── chunking/
│   │   ├── pdf_extractor.py     # fitz → yields (page_num, text)
│   │   ├── token_counter.py     # tiktoken wrapper → count_tokens()
│   │   ├── text_splitter.py     # token-bounded overlapping splitter
│   │   └── chunking_service.py  # orchestrates chunking for one PDF
│   ├── triage/
│   │   ├── prompts.py           # system prompt + make_user_prompt()
│   │   ├── llm_client.py        # async LiteLLM wrapper with retry
│   │   ├── triage_classifier.py # parses LLM response → TriageResult
│   │   └── triage_service.py    # async semaphore orchestrator
│   └── nlp/
│       ├── conditionality_scorer.py  # spaCy mark dep parse scorer
│       ├── deontic_scorer.py         # modal POS tag weighted scorer
│       ├── cross_reference_scorer.py # regex external/internal ref scorer
│       ├── jurisdiction_scorer.py    # EntityRuler tier-proximity scorer
│       └── nlp_service.py            # orchestrates all scorers, persists NlpResult
└── cli/
    └── main.py             # typer app: chunk / triage / nlp commands
```

### SQLite Schema
Two tables. The schema is owned by `db/migrations.py` and nowhere else.

**`chunks`** — populated by Step 1, never modified after insert
- `id`, `source_doc`, `page_number`, `chunk_index`, `char_start`, `char_end`, `token_count`, `text`, `created_at`
- Unique index on `(source_doc, chunk_index)`

**`triage_results`** — populated by Step 2, one row per chunk after triage
- `id`, `chunk_id` (FK → chunks.id), `is_relevant` (0/1), `model_used`, `triage_timestamp`, `raw_response`
- Unique index on `chunk_id` — enforces one triage result per chunk

**`nlp_results`** — populated by Step 3, one row per chunk per scorer
- `id`, `chunk_id` (FK → chunks.id), `scorer` (text enum), `score` (real), `flagged` (0/1), `detail` (JSON blob)
- Unique index on `(chunk_id, scorer)` — enforces one score per scorer per chunk
- Only chunks where `triage_results.is_relevant = 1` are scored

### Resumability Invariant
A chunk is "processed" if and only if a row exists in `triage_results` with `chunk_id = chunks.id`. No status column. No state machine. The LEFT JOIN / WHERE NULL query in `triage_repository.get_unprocessed_chunk_ids` is the sole mechanism for resumability.

---

## Async Pattern

The semaphore lives in `triage_service.py` only. Pattern:
1. Fetch all unprocessed chunk IDs (single sync DB query)
2. Create one coroutine per chunk ID
3. `asyncio.gather(*coroutines, return_exceptions=True)` — one failure does not cancel others
4. Each coroutine acquires `asyncio.Semaphore` before calling `litellm.acompletion`
5. DB writes are synchronous — safe because asyncio is single-threaded and writes happen outside `await` points

`sqlite3.Connection` is never shared across threads. No `aiosqlite` needed.

---

## Configuration

- **Secrets** (API keys) → `.env` only, loaded by `python-dotenv`
- **Pipeline settings** → `config.yaml`, loaded by `config.py` into frozen `PipelineConfig` dataclass
- **Never** hardcode model names, paths, or numeric parameters outside `config.yaml`

### config.yaml structure
```yaml
pipeline:
  chunk_size_tokens: 512
  overlap_tokens: 102        # 20% of 512
  input_dir: "data/input"
  database_path: "data/pipeline.db"

triage:
  model: "gpt-4o-mini"
  max_concurrent: 10
  max_retries: 3

nlp:
  thresholds:
    conditionality: 2.0
    deontic: 1.0
    cross_reference: 2.0
    jurisdiction: 2.0
```

---

## Tech Stack
- **Python 3.11+** via `uv`
- **pymupdf (fitz)** — PDF text extraction
- **tiktoken** — token counting (cl100k_base encoding)
- **LiteLLM** — model-agnostic async LLM calls
- **typer** — CLI
- **pyyaml** — config loading
- **python-dotenv** — secret loading
- **sqlite3** (stdlib) — persistence, no ORM

---

## Commit Discipline
Commit after each logical unit of work:
1. Project scaffold (pyproject.toml, config.yaml, .env.example, .gitignore)
2. Models and config loader
3. DB layer (connection, migrations, repositories)
4. Chunking layer (extractor, splitter, service)
5. Triage layer (prompts, client, classifier, service)
6. CLI layer
7. NLP layer (scorers, service)
8. Export utilities

Each commit message must describe the WHY, not the what.
