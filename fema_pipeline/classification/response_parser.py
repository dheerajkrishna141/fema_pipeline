from __future__ import annotations

import json
import logging

from fema_pipeline.models import ClassificationResult

log = logging.getLogger(__name__)

_VALID_CLASSES = frozenset({
    "conditionality_collapse",
    "jurisdiction_misattribution",
    "temporal_reasoning_failure",
    "cross_reference_overconfidence",
    "deontic_softening",
    "hallucination_specificity",
})


def parse_response(raw: str, chunk_id: int, model_used: str) -> ClassificationResult:
    try:
        data = json.loads(raw.strip())
    except json.JSONDecodeError as e:
        raise ValueError(f"chunk_id={chunk_id}: invalid JSON from model: {e}\nraw={raw!r}") from e

    vuln_class = str(data.get("vulnerability_class", "")).strip()
    if vuln_class not in _VALID_CLASSES:
        raise ValueError(
            f"chunk_id={chunk_id}: unknown vulnerability_class={vuln_class!r}. "
            f"Valid: {sorted(_VALID_CLASSES)}"
        )

    confidence = data.get("confidence")
    if not isinstance(confidence, (int, float)) or not (0.0 <= float(confidence) <= 1.0):
        raise ValueError(f"chunk_id={chunk_id}: confidence must be float 0–1, got {confidence!r}")

    explanation = str(data.get("explanation", "")).strip()
    scenario_question = str(data.get("scenario_question", "")).strip()
    scenario_quote = str(data.get("scenario_quote", "")).strip()

    if not explanation or not scenario_question or not scenario_quote:
        raise ValueError(
            f"chunk_id={chunk_id}: explanation, scenario_question, and scenario_quote must be non-empty"
        )

    log.debug(
        "parsed classification chunk_id=%d class=%s confidence=%.2f",
        chunk_id, vuln_class, float(confidence),
    )
    return ClassificationResult(
        chunk_id=chunk_id,
        model_used=model_used,
        vulnerability_class=vuln_class,
        confidence=float(confidence),
        explanation=explanation,
        scenario_question=scenario_question,
        scenario_quote=scenario_quote,
        raw_response=raw,
    )
