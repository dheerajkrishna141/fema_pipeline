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


@dataclass
class NlpResult:
    chunk_id: int
    scorer: str
    score: float
    flagged: bool
    detail: str | None = None


@dataclass
class ClassificationResult:
    chunk_id: int
    model_used: str
    vulnerability_class: str
    confidence: float
    explanation: str
    scenario_question: str
    scenario_quote: str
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
    nlp_conditionality_threshold: float
    nlp_deontic_threshold: float
    nlp_cross_reference_threshold: float
    nlp_jurisdiction_threshold: float
    nlp_ceil_conditionality: float
    nlp_ceil_deontic: float
    nlp_ceil_cross_reference: float
    nlp_ceil_jurisdiction: float
    nlp_weight_conditionality: float
    nlp_weight_deontic: float
    nlp_weight_cross_reference: float
    nlp_weight_jurisdiction: float
    nlp_composite_discard_threshold: float
    nlp_composite_scorer_flag_threshold: float
    classification_model: str
    classification_max_concurrent: int
    classification_max_retries: int
