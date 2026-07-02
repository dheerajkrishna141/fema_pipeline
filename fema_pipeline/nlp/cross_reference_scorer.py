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


def score(text: str) -> tuple[float, str]:
    external_matches = _EXTERNAL_PATTERN.findall(text)
    internal_matches = _INTERNAL_PATTERN.findall(text)

    raw_score = len(external_matches) * 1.0 + len(internal_matches) * 0.5
    detail = {
        "external": external_matches,
        "internal": [m.strip() for m in internal_matches],
    }
    log.debug("cross_reference: external=%s internal=%s score=%.3f", external_matches, [m.strip() for m in internal_matches], raw_score)
    return raw_score, json.dumps(detail)


SCORER_NAME = _SCORER_NAME
