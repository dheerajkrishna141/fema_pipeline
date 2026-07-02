from __future__ import annotations

import json

from fema_pipeline.models import TriageResult


class TriageParseError(Exception):
    pass


def parse_triage_response(
    raw_response: str,
    chunk_id: int,
    model_used: str,
) -> TriageResult:
    try:
        parsed = json.loads(raw_response.strip())
        is_relevant = bool(parsed["relevant"])
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        raise TriageParseError(
            f"Could not parse triage response for chunk_id={chunk_id}: {raw_response!r}"
        ) from e

    return TriageResult(
        chunk_id=chunk_id,
        is_relevant=is_relevant,
        model_used=model_used,
        raw_response=raw_response,
    )
