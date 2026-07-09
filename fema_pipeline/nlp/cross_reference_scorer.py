from __future__ import annotations

import json
import logging
import re

log = logging.getLogger(__name__)

_EXTERNAL_PATTERN = re.compile(
    r"(?:"
    r"§\s*\d[\d.]*"
    r"|\d+\s+C\.?F\.?R\.?\s+[\d.]+"
    r"|U\.?S\.?C\.?\s+§?\s*\d[\d.]*"
    r")",
    re.IGNORECASE,
)

_INTERNAL_PATTERN = re.compile(
    r"(?:"
    r"pursuant\s+to"
    r"|as\s+defined\s+in"
    r"|incorporated\s+by\s+reference"
    r"|see\s+also"
    r"|in\s+accordance\s+with"
    r"|subject\s+to\s+(?:section|§)"
    r"|referenced\s+in"
    r")",
    re.IGNORECASE,
)

_SCORER_NAME = "cross_reference"
_CAP = 999.0


def score(text: str) -> tuple[float, str]:
    external_matches = _EXTERNAL_PATTERN.findall(text)
    internal_matches = _INTERNAL_PATTERN.findall(text)

    raw = len(external_matches) * 1.0 + len(internal_matches) * 0.5
    score = min(raw, _CAP)
    detail = {
        "external": external_matches,
        "internal": [m.strip() for m in internal_matches],
        "raw": raw,
        "cap": _CAP,
    }
    log.debug("cross_reference: external=%s internal=%s raw=%.3f score=%.3f", external_matches, [m.strip() for m in internal_matches], raw, score)
    return score, json.dumps(detail)


SCORER_NAME = _SCORER_NAME
