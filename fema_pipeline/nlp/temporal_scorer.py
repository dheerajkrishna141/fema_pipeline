from __future__ import annotations

import json
import logging
import re

import spacy
from spacy.tokens import Doc

log = logging.getLogger(__name__)

_TIME_UNIT_LEMMAS = {
    "day", "week", "month", "year",
    "hour", "minute",
}

_DEADLINE_PATTERN = re.compile(
    r"(?:"
    r"no\s+later\s+than"
    r"|prior\s+to"
    r"|not\s+later\s+than"
    r"|on\s+or\s+before"
    r"|by\s+the\s+end\s+of"
    r"|within\s+(?:the\s+)?\w+\s+(?:calendar\s+|business\s+)?days?\s+of"
    r"|upon\s+(?:declaration|approval|award|obligation|closeout|submission|execution|termination|expiration)"
    r"|following\s+the\s+(?:declaration|disaster|incident|event|storm|hurricane|flood|earthquake|emergency)"
    r"|after\s+the\s+(?:declaration|disaster|incident|event|storm|hurricane|flood|earthquake|emergency)"
    r"|before\s+the\s+(?:declaration|disaster|incident|event|storm|hurricane|flood|earthquake|emergency)"
    r")",
    re.IGNORECASE,
)

_PHASE_PATTERN = re.compile(
    r"(?:"
    r"incident\s+period"
    r"|performance\s+period"
    r"|period\s+of\s+performance"
    r"|covered\s+period"
    r"|emergency\s+period"
    r"|recovery\s+phase"
    r"|immediate\s+(?:threat|response|phase)"
    r"|major\s+disaster\s+declaration"
    r"|emergency\s+declaration"
    r"|presidential\s+declaration"
    r"|declared\s+disaster"
    r"|disaster\s+declaration"
    r"|post.?disaster"
    r"|pre.?disaster"
    r"|during\s+the\s+(?:disaster|emergency|response|recovery)"
    r"|closeout"
    r"|transition\s+period"
    r"|activation\s+period"
    r"|period\s+of\s+availability"
    r")",
    re.IGNORECASE,
)

_SCORER_NAME = "temporal"


def _count_num_time_spans(doc: Doc) -> list[str]:
    hits: list[str] = []
    for token in doc:
        if token.pos_ == "NUM":
            next_token = doc[token.i + 1] if token.i + 1 < len(doc) else None
            if next_token is not None and next_token.lemma_.lower() in _TIME_UNIT_LEMMAS:
                hits.append(f"{token.text} {next_token.text}")
    return hits


def _score_doc(doc: Doc) -> tuple[float, dict[str, object]]:
    num_time_hits = _count_num_time_spans(doc)

    text = doc.text
    deadline_hits = _DEADLINE_PATTERN.findall(text)
    phase_hits = _PHASE_PATTERN.findall(text)

    score = float(len(num_time_hits) + len(deadline_hits) + len(phase_hits))
    detail: dict[str, object] = {
        "num_time_spans": num_time_hits,
        "deadline_phrases": [m.strip() for m in deadline_hits],
        "phase_terms": [m.strip() for m in phase_hits],
    }
    log.debug(
        "temporal: num_time=%d deadlines=%d phases=%d score=%.1f",
        len(num_time_hits), len(deadline_hits), len(phase_hits), score,
    )
    return score, detail


def score(text: str, nlp: spacy.language.Language) -> tuple[float, str]:
    doc = nlp(text)
    raw_score, detail = _score_doc(doc)
    return raw_score, json.dumps(detail)


SCORER_NAME = _SCORER_NAME
