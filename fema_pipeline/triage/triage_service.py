from __future__ import annotations

import asyncio
import logging
import sqlite3

from fema_pipeline.db.triage_repository import (
    get_chunk_text_by_id,
    get_unprocessed_chunk_ids,
    get_triage_stats,
    insert_triage_result,
)
from fema_pipeline.models import PipelineConfig
from fema_pipeline.triage.llm_client import call_llm
from fema_pipeline.triage.prompts import SYSTEM_PROMPT, make_user_prompt
from fema_pipeline.triage.triage_classifier import TriageParseError, parse_triage_response

logger = logging.getLogger(__name__)


async def run_triage(
    config: PipelineConfig,
    conn: sqlite3.Connection,
) -> tuple[int, int]:
    pending_ids = get_unprocessed_chunk_ids(conn)

    if not pending_ids:
        logger.info("No unprocessed chunks found — triage is already complete.")
        stats = get_triage_stats(conn)
        return stats["total"], stats["relevant"]

    logger.info(f"Starting triage on {len(pending_ids)} unprocessed chunks.")

    semaphore = asyncio.Semaphore(config.max_concurrent)
    results = await asyncio.gather(
        *[_triage_one(chunk_id, semaphore, config, conn) for chunk_id in pending_ids],
        return_exceptions=True,
    )

    errors = [r for r in results if isinstance(r, BaseException)]
    if errors:
        for err in errors:
            logger.error(f"Triage error: {err}")

    stats = get_triage_stats(conn)
    logger.info(
        f"Triage complete. total={stats['total']} relevant={stats['relevant']} "
        f"discarded={stats['discarded']} errors={len(errors)}"
    )
    return stats["total"], stats["relevant"]


async def _triage_one(
    chunk_id: int,
    semaphore: asyncio.Semaphore,
    config: PipelineConfig,
    conn: sqlite3.Connection,
) -> None:
    async with semaphore:
        text = get_chunk_text_by_id(conn, chunk_id)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": make_user_prompt(text)},
        ]

        raw = await call_llm(
            messages=messages,
            model=config.triage_model,
            max_retries=config.max_retries,
        )

        try:
            result = parse_triage_response(raw, chunk_id, config.triage_model)
        except TriageParseError:
            logger.warning(
                f"Parse failed for chunk_id={chunk_id}, marking as relevant to avoid data loss."
            )
            from fema_pipeline.models import TriageResult
            result = TriageResult(
                chunk_id=chunk_id,
                is_relevant=True,
                model_used=config.triage_model,
                raw_response=raw,
            )

        insert_triage_result(conn, result)
        logger.debug(f"chunk_id={chunk_id} relevant={result.is_relevant}")
