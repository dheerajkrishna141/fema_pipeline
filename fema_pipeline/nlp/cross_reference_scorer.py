from __future__ import annotations

import json
import re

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
    return raw_score, json.dumps(detail)


SCORER_NAME = _SCORER_NAME
