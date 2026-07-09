from __future__ import annotations

import json
import logging

import spacy
from spacy.tokens import Doc

log = logging.getLogger(__name__)

_MODAL_WEIGHTS: dict[str, float] = {
    "shall": 1.0,
    "must": 1.0,
    "will": 1.0,
    "should": 1.0,
    "may": 1.0,
}

_PHRASE_WEIGHTS: list[tuple[str, float]] = [
    ("is encouraged", 1.0),
    ("is authorized", 1.0),
    ("are encouraged", 1.0),
    ("are authorized", 1.0),
]

_SCORER_NAME = "deontic_modal"
_CAP = 999.0


def _score_doc(doc: Doc) -> tuple[float, dict[str, object]]:
    total_weight = 0.0
    modal_hits: dict[str, int] = {}

    for token in doc:
        if token.tag_ == "MD":
            lemma = token.lemma_.lower()
            weight = _MODAL_WEIGHTS.get(lemma, 0.0)
            if weight > 0:
                total_weight += weight
                modal_hits[lemma] = modal_hits.get(lemma, 0) + 1

    text_lower = doc.text.lower()
    for phrase, weight in _PHRASE_WEIGHTS:
        count = text_lower.count(phrase)
        if count:
            total_weight += weight * count
            modal_hits[phrase] = count

    score = min(total_weight, _CAP)
    detail = {"modal_hits": modal_hits, "total_weight": total_weight, "cap": _CAP}
    log.debug("deontic: modal_hits=%s total_weight=%.2f score=%.3f", modal_hits, total_weight, score)
    return score, detail


def score(text: str, nlp: spacy.language.Language) -> tuple[float, str]:
    doc = nlp(text)
    raw_score, detail = _score_doc(doc)
    return raw_score, json.dumps(detail)


SCORER_NAME = _SCORER_NAME
