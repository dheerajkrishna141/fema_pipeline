from __future__ import annotations

import asyncio
import logging
import sqlite3

from fema_pipeline.classification import prompts, response_parser
from fema_pipeline.db import classification_repository
from fema_pipeline.models import PipelineConfig
from fema_pipeline.triage.llm_client import call_llm

log = logging.getLogger(__name__)


async def _classify_chunk(
    chunk_id: int,
    config: PipelineConfig,
    conn: sqlite3.Connection,
    semaphore: asyncio.Semaphore,
) -> bool:
    chunk_text, flagged_scorers = classification_repository.get_chunk_with_composite_detail(
        conn, chunk_id
    )
    messages = [
        {"role": "system", "content": prompts.SYSTEM_PROMPT},
        {"role": "user", "content": prompts.make_user_prompt(chunk_text, flagged_scorers)},
    ]

    async with semaphore:
        raw = await call_llm(messages, config.classification_model, config.classification_max_retries)

    try:
        result = response_parser.parse_response(raw, chunk_id, config.classification_model)
    except ValueError as e:
        log.warning("classification parse error: %s", e)
        return False

    classification_repository.insert_classification_result(conn, result)
    log.debug(
        "chunk_id=%d classified as %s (confidence=%.2f)",
        chunk_id, result.vulnerability_class, result.confidence,
    )
    return True


async def run_classification(
    config: PipelineConfig, conn: sqlite3.Connection
) -> dict[str, int]:
    chunk_ids = classification_repository.get_unclassified_composite_flagged_chunk_ids(conn)
    log.info(
        "classification model=%s concurrency=%d chunks_to_classify=%d",
        config.classification_model, config.classification_max_concurrent, len(chunk_ids),
    )

    if not chunk_ids:
        log.info("no chunks to classify")
        return classification_repository.get_classification_stats(conn)

    semaphore = asyncio.Semaphore(config.classification_max_concurrent)
    tasks = [
        _classify_chunk(chunk_id, config, conn, semaphore)
        for chunk_id in chunk_ids
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    errors = sum(1 for r in results if isinstance(r, Exception) or r is False)
    if errors:
        log.warning("%d chunks failed classification", errors)

    return classification_repository.get_classification_stats(conn)
