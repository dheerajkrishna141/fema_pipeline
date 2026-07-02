from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Chunk:
    source_doc: str
    page_number: int
    chunk_index: int
    char_start: int
    char_end: int
    token_count: int
    text: str
    id: int | None = field(default=None)


@dataclass
class TriageResult:
    chunk_id: int
    is_relevant: bool
    model_used: str
    raw_response: str


@dataclass(frozen=True)
class PipelineConfig:
    chunk_size_tokens: int
    overlap_tokens: int
    input_dir: str
    database_path: str
    triage_model: str
    max_concurrent: int
    max_retries: int
