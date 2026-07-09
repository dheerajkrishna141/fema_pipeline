from __future__ import annotations

import json
import logging

import spacy

log = logging.getLogger(__name__)
from spacy.language import Language
from spacy.tokens import Doc

_JURISDICTION_TIERS: dict[str, str] = {
    "fema": "federal",
    "the agency": "federal",
    "sba": "federal",
    "hud": "federal",
    "federal": "federal",
    "state": "state",
    "territory": "state",
    "commonwealth": "state",
    "sltt": "state",
    "tribal government": "tribal",
    "tribe": "tribal",
    "tribal": "tribal",
    "indian tribe": "tribal",
    "local government": "local",
    "local": "local",
    "municipality": "local",
    "county": "local",
    "city": "local",
    "subrecipient": "applicant",
    "recipient": "applicant",
    "applicant": "applicant",
    "eligible entity": "applicant",
    "public assistance applicant": "applicant",
    "grant recipient": "applicant",
}

_SCORER_NAME = "jurisdiction"
_CAP = 999.0

_RULER_NAME = "jurisdiction_ruler"


def build_nlp(base_nlp: Language) -> Language:
    """Add EntityRuler for jurisdiction terms if not already present."""
    if _RULER_NAME in base_nlp.pipe_names:
        return base_nlp

    ruler = base_nlp.add_pipe("entity_ruler", name=_RULER_NAME, before="ner")
    patterns = [
        {"label": "JURISDICTION", "pattern": term}
        for term in _JURISDICTION_TIERS
    ]
    ruler.add_patterns(patterns)  # type: ignore[attr-defined]
    return base_nlp


def _score_doc(doc: Doc) -> tuple[float, dict[str, object]]:
    tiers_found: set[str] = set()
    entities_found: list[str] = []

    for ent in doc.ents:
        if ent.label_ == "JURISDICTION":
            term = ent.text.lower()
            tier = _JURISDICTION_TIERS.get(term)
            if tier:
                tiers_found.add(tier)
                entities_found.append(ent.text)

    distinct_tier_count = len(tiers_found)
    raw = float(distinct_tier_count * (distinct_tier_count - 1))
    score = min(raw, _CAP)
    detail = {"tiers": sorted(tiers_found), "entities": entities_found, "raw": raw, "cap": _CAP}
    log.debug("jurisdiction: tiers=%s entities=%s distinct_tiers=%d raw=%.3f score=%.3f", sorted(tiers_found), entities_found, distinct_tier_count, raw, score)
    return score, detail


def score(text: str, nlp: Language) -> tuple[float, str]:
    doc = nlp(text)
    raw_score, detail = _score_doc(doc)
    return raw_score, json.dumps(detail)


SCORER_NAME = _SCORER_NAME
