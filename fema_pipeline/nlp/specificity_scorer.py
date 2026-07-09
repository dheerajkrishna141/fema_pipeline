from __future__ import annotations

import json
import logging
import re

log = logging.getLogger(__name__)

_NUMERIC_PATTERN = re.compile(
    r"(?:"
    r"\$\s*[\d,]+(?:\.\d+)?(?:\s*(?:million|billion|thousand))?"
    r"|\d+(?:\.\d+)?\s*%"
    r"|(?:100|[1-9]\d?)\s+percent"
    r"|\d+(?:,\d{3})*\s+(?:square\s+feet|acres?|linear\s+feet|dwelling\s+units?|households?|structures?)"
    r"|(?:not\s+to\s+exceed|at\s+least|no\s+more\s+than|no\s+less\s+than|up\s+to)\s+\$\s*[\d,]+"
    r"|(?:not\s+to\s+exceed|at\s+least|no\s+more\s+than|no\s+less\s+than|up\s+to)\s+\d+(?:\.\d+)?\s*%"
    r")",
    re.IGNORECASE,
)

_IDENTIFIER_PATTERN = re.compile(
    r"(?:"
    r"FEMA\s+(?:Form\s+)?\d[\d\-]+"
    r"|SF-\d+"
    r"|Standard\s+Form\s+\d+"
    r"|OMB\s+(?:Control\s+)?No\.?\s*\d{4}-\d{4}"
    r"|(?:BRIC|HMGP|NFIP|CDBG-DR|PA|IA|SBA)\b"
    r"|Category\s+[A-G]\b"
    r"|(?:ASCE|IBC|IRC|NFPA|IEEE)\s*\d+"
    r"|44\s+C\.?F\.?R\.?\s+Part\s+\d+"
    r"|Stafford\s+Act\s+[Ss]ection\s+\d+"
    r")",
    re.IGNORECASE,
)

# Negative lookahead excludes cases where the presupposing phrase is
# immediately resolved by a numeric value or citation — those are
# self-contained and already captured by _NUMERIC_PATTERN or
# cross_reference_scorer. The gap pattern only fires when the value
# is absent or deferred.
_SPECIFICITY_GAP_PATTERN = re.compile(
    r"(?:"
    r"(?:shall|must|will)\s+not\s+exceed(?!\s*[\$\d§])"
    r"|(?:shall|must|will)\s+be\s+at\s+least(?!\s*[\$\d§])"
    r"|as\s+determined\s+by(?!\s+the\s+(?:applicant|recipient|grantee))"
    r"|as\s+established\s+(?:in|by|under)"
    r"|applicable\s+(?:threshold|limit|rate|standard|criteria|requirement)s?"
    r"|current\s+(?:published|applicable|established)\s+(?:rates?|limits?|thresholds?|standards?)"
    r"|in\s+accordance\s+with\s+(?:applicable|current|established)\s+(?:standards?|requirements?|criteria)"
    r"|(?:the\s+)?(?:established|published|approved)\s+(?:cost|rate|limit|threshold)s?"
    r"|amount\s+(?:determined|established|calculated)\s+(?:by|under|pursuant\s+to)"
    r")",
    re.IGNORECASE,
)

_SCORER_NAME = "specificity"


def score(text: str) -> tuple[float, str]:
    numeric_hits = _NUMERIC_PATTERN.findall(text)
    identifier_hits = _IDENTIFIER_PATTERN.findall(text)
    gap_hits = _SPECIFICITY_GAP_PATTERN.findall(text)

    raw_score = float(len(numeric_hits) + len(identifier_hits) + len(gap_hits))
    detail = {
        "numeric_hits": [m.strip() for m in numeric_hits],
        "identifier_hits": [m.strip() for m in identifier_hits],
        "specificity_gap_hits": [m.strip() for m in gap_hits],
    }
    log.debug(
        "specificity: numeric=%d identifiers=%d gaps=%d score=%.1f",
        len(numeric_hits), len(identifier_hits), len(gap_hits), raw_score,
    )
    return raw_score, json.dumps(detail)


SCORER_NAME = _SCORER_NAME
