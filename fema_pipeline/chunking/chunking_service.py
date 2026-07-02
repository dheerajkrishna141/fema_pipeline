from __future__ import annotations

import sqlite3
from pathlib import Path

from fema_pipeline.chunking.pdf_extractor import extract_pages
from fema_pipeline.chunking.text_splitter import split_page_text
from fema_pipeline.chunking.token_counter import count_tokens
from fema_pipeline.db.chunk_repository import insert_chunk, source_doc_exists
from fema_pipeline.models import PipelineConfig


def process_pdf(
    pdf_path: Path,
    config: PipelineConfig,
    conn: sqlite3.Connection,
) -> int:
    source_doc = pdf_path.name

    if source_doc_exists(conn, source_doc):
        return 0

    chunk_index = 0
    total_inserted = 0

    for page_number, page_text in extract_pages(pdf_path):
        page_chunks = split_page_text(
            page_number=page_number,
            text=page_text,
            source_doc=source_doc,
            chunk_index_offset=chunk_index,
            config=config,
            count_tokens=count_tokens,
        )
        for chunk in page_chunks:
            insert_chunk(conn, chunk)
            total_inserted += 1

        chunk_index += len(page_chunks)

    return total_inserted
