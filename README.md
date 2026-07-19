# FEMA Pipeline

A modular, resumable pipeline for processing FEMA regulatory PDFs to identify chunks exhibiting vulnerability classes relevant to AI-in-Government research.

## Pipeline Stages

![Pipeline Diagram](docs/pipeline.png)

1. **`chunk`** — Extract text from a PDF and split it into 512-token overlapping chunks. Persists to the `chunks` table.
2. **`triage`** — Async LLM binary classification to discard irrelevant chunks (TOC, index, preface, etc.). Persists to `triage_results`.
3. **`nlp`** — Syntactic scoring of triage-relevant chunks across six vulnerability scorers (conditionality, deontic, cross-reference, jurisdiction, temporal, specificity). Persists to `nlp_results`.
4. **`classify`** — Async LLM semantic classification on NLP-flagged chunks to assign final vulnerability classes. Persists to `classification_results`.

Each stage is resumable: rerunning a command picks up only chunks that haven't been processed by that stage.

## Setup

Requires Python 3.11+ and [`uv`](https://docs.astral.sh/uv/).

```bash
git clone <repo-url>
cd fema_pipeline
uv sync
uv run python -m spacy download en_core_web_sm
```

Copy the environment template and add your API key (only the one matching your configured model is required):

```bash
cp .env.example .env
# edit .env → set ANTHROPIC_API_KEY / OPENAI_API_KEY / GEMINI_API_KEY
```

Adjust models, thresholds, and concurrency in `config.yaml`.

## Running the Pipeline

**1. Add input PDFs** to `data/input/`:

```bash
cp /path/to/your/*.pdf data/input/
```

**2. Chunk each PDF** (run once per file):

```bash
uv run fema chunk data/input/<filename>.pdf
```

**3. Triage** all unprocessed chunks:

```bash
uv run fema triage
```

**4. NLP scoring** on triage-relevant chunks:

```bash
uv run fema nlp
```

**5. LLM classification** on NLP-flagged chunks:

```bash
uv run fema classify
```

Add `-v` to any command for debug logging.

## Exporting Results

Export `chunks` and `classification_results` tables to CSV for inspection in Excel:

```bash
uv run python scripts/export_db.py
```

CSVs are written to `exports/`. Override paths with `--db` and `--out`:

```bash
uv run python scripts/export_db.py --db data/pipeline.db --out exports/
```
