from __future__ import annotations

import logging
import sqlite3

import spacy

from fema_pipeline.db import nlp_repository
from fema_pipeline.models import NlpResult, PipelineConfig

from fema_pipeline.nlp import (
    conditionality_scorer,
    cross_reference_scorer,
    deontic_scorer,
    jurisdiction_scorer,
    specificity_scorer,
    temporal_scorer,
)

log = logging.getLogger(__name__)

_SCORERS: list[str] = [
    conditionality_scorer.SCORER_NAME,
    deontic_scorer.SCORER_NAME,
    cross_reference_scorer.SCORER_NAME,
    jurisdiction_scorer.SCORER_NAME,
    temporal_scorer.SCORER_NAME,
    specificity_scorer.SCORER_NAME,
]


def _threshold(scorer_name: str, config: PipelineConfig) -> float:
    mapping = {
        conditionality_scorer.SCORER_NAME: config.nlp_conditionality_threshold,
        deontic_scorer.SCORER_NAME: config.nlp_deontic_threshold,
        cross_reference_scorer.SCORER_NAME: config.nlp_cross_reference_threshold,
        jurisdiction_scorer.SCORER_NAME: config.nlp_jurisdiction_threshold,
        temporal_scorer.SCORER_NAME: config.nlp_temporal_threshold,
        specificity_scorer.SCORER_NAME: config.nlp_specificity_threshold,
    }
    return mapping[scorer_name]


def _score_chunk(scorer_name: str, text: str, nlp: spacy.language.Language) -> tuple[float, str]:
    if scorer_name == conditionality_scorer.SCORER_NAME:
        return conditionality_scorer.score(text, nlp)
    if scorer_name == deontic_scorer.SCORER_NAME:
        return deontic_scorer.score(text, nlp)
    if scorer_name == cross_reference_scorer.SCORER_NAME:
        return cross_reference_scorer.score(text)
    if scorer_name == jurisdiction_scorer.SCORER_NAME:
        return jurisdiction_scorer.score(text, nlp)
    if scorer_name == temporal_scorer.SCORER_NAME:
        return temporal_scorer.score(text, nlp)
    if scorer_name == specificity_scorer.SCORER_NAME:
        return specificity_scorer.score(text)
    raise ValueError(f"Unknown scorer: {scorer_name}")


def run_nlp(config: PipelineConfig, conn: sqlite3.Connection) -> dict[str, dict[str, int]]:
    nlp = spacy.load("en_core_web_sm")
    jurisdiction_scorer.build_nlp(nlp)

    for scorer_name in _SCORERS:
        threshold = _threshold(scorer_name, config)
        chunk_ids = nlp_repository.get_unscored_relevant_chunk_ids(conn, scorer_name)
        log.info("scorer=%s threshold=%.2f chunks_to_score=%d", scorer_name, threshold, len(chunk_ids))

        for chunk_id in chunk_ids:
            text = nlp_repository.get_chunk_text_by_id(conn, chunk_id)
            raw_score, detail = _score_chunk(scorer_name, text, nlp)
            flagged = raw_score >= threshold
            log.debug(
                "scorer=%s chunk_id=%d score=%.3f flagged=%s",
                scorer_name, chunk_id, raw_score, flagged,
            )
            nlp_repository.insert_nlp_result(
                conn,
                NlpResult(
                    chunk_id=chunk_id,
                    scorer=scorer_name,
                    score=raw_score,
                    flagged=flagged,
                    detail=detail,
                ),
            )

    stats = nlp_repository.get_nlp_stats(conn)
    for scorer_name, counts in stats.items():
        log.info("scorer=%s flagged=%d/%d", scorer_name, counts["flagged"], counts["total"])
    return stats
