from __future__ import annotations

import json
import logging

from fema_pipeline.models import PipelineConfig
from fema_pipeline.nlp import (
    conditionality_scorer,
    cross_reference_scorer,
    deontic_scorer,
    jurisdiction_scorer,
)

log = logging.getLogger(__name__)

SCORER_NAME = "composite"

_INDIVIDUAL_SCORERS = [
    conditionality_scorer.SCORER_NAME,
    deontic_scorer.SCORER_NAME,
    cross_reference_scorer.SCORER_NAME,
    jurisdiction_scorer.SCORER_NAME,
]


def score(raw_scores: dict[str, float], config: PipelineConfig) -> tuple[float, str]:
    ceilings = {
        conditionality_scorer.SCORER_NAME: config.nlp_ceil_conditionality,
        deontic_scorer.SCORER_NAME: config.nlp_ceil_deontic,
        cross_reference_scorer.SCORER_NAME: config.nlp_ceil_cross_reference,
        jurisdiction_scorer.SCORER_NAME: config.nlp_ceil_jurisdiction,
    }
    weights = {
        conditionality_scorer.SCORER_NAME: config.nlp_weight_conditionality,
        deontic_scorer.SCORER_NAME: config.nlp_weight_deontic,
        cross_reference_scorer.SCORER_NAME: config.nlp_weight_cross_reference,
        jurisdiction_scorer.SCORER_NAME: config.nlp_weight_jurisdiction,
    }

    normalized: dict[str, float] = {}
    for scorer_name in _INDIVIDUAL_SCORERS:
        raw = raw_scores.get(scorer_name, 0.0)
        normalized[scorer_name] = min(raw, ceilings[scorer_name]) / ceilings[scorer_name]

    composite = sum(normalized[s] * weights[s] for s in _INDIVIDUAL_SCORERS)

    flagged_scorers = [
        s for s in _INDIVIDUAL_SCORERS
        if normalized[s] >= config.nlp_composite_scorer_flag_threshold
    ]

    detail = {
        "normalized": {k: round(v, 4) for k, v in normalized.items()},
        "flagged_scorers": flagged_scorers,
        "composite": round(composite, 4),
    }
    log.debug(
        "composite: normalized=%s composite=%.4f flagged_scorers=%s",
        normalized, composite, flagged_scorers,
    )
    return composite, json.dumps(detail)
