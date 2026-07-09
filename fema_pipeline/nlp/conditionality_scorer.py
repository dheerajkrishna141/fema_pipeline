from __future__ import annotations

import json
import logging

import spacy
from spacy.tokens import Doc

log = logging.getLogger(__name__)

_TRIGGER_LEMMAS = {
    "if", "unless", "until", "although", "though", "whereas",
    "provided", "notwithstanding", "except", "whether",
}

_SCORER_NAME = "conditionality"
_CAP = 999.0


def _score_doc(doc: Doc) -> tuple[float, dict[str, object]]:
    trigger_count = 0
    max_depth = 0
    triggers_found: list[str] = []

    for token in doc:
        if token.dep_ == "mark" and token.lemma_.lower() in _TRIGGER_LEMMAS:
            trigger_count += 1
            triggers_found.append(token.text.lower())

        depth = 0
        ancestor = token
        seen: set[int] = set()
        while ancestor.head is not ancestor and ancestor.i not in seen:
            seen.add(ancestor.i)
            depth += 1
            ancestor = ancestor.head
        max_depth = max(max_depth, depth)

    raw = (trigger_count * 1.5) + (max_depth * 0.1)
    score = min(raw, _CAP)
    detail = {"trigger_count": trigger_count, "max_depth": max_depth, "triggers": triggers_found, "raw": raw, "cap": _CAP}
    log.debug("conditionality: trigger_count=%d max_depth=%d triggers=%s raw=%.3f score=%.3f", trigger_count, max_depth, triggers_found, raw, score)
    return score, detail


def score(text: str, nlp: spacy.language.Language) -> tuple[float, str]:
    doc = nlp(text)
    raw_score, detail = _score_doc(doc)
    return raw_score, json.dumps(detail)


SCORER_NAME = _SCORER_NAME
