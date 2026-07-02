from __future__ import annotations

import sqlite3

from fema_pipeline.models import Chunk


def insert_chunk(conn: sqlite3.Connection, chunk: Chunk) -> int:
    cursor = conn.execute(
        """
        INSERT OR IGNORE INTO chunks
            (source_doc, page_number, chunk_index, char_start, char_end, token_count, text)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            chunk.source_doc,
            chunk.page_number,
            chunk.chunk_index,
            chunk.char_start,
            chunk.char_end,
            chunk.token_count,
            chunk.text,
        ),
    )
    conn.commit()
    return cursor.lastrowid or 0


def get_chunks_by_source(conn: sqlite3.Connection, source_doc: str) -> list[Chunk]:
    rows = conn.execute(
        "SELECT * FROM chunks WHERE source_doc = ? ORDER BY chunk_index ASC",
        (source_doc,),
    ).fetchall()
    return [_row_to_chunk(row) for row in rows]


def get_all_chunks(conn: sqlite3.Connection) -> list[Chunk]:
    rows = conn.execute("SELECT * FROM chunks ORDER BY id ASC").fetchall()
    return [_row_to_chunk(row) for row in rows]


def source_doc_exists(conn: sqlite3.Connection, source_doc: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM chunks WHERE source_doc = ? LIMIT 1", (source_doc,)
    ).fetchone()
    return row is not None


def _row_to_chunk(row: sqlite3.Row) -> Chunk:
    return Chunk(
        id=row["id"],
        source_doc=row["source_doc"],
        page_number=row["page_number"],
        chunk_index=row["chunk_index"],
        char_start=row["char_start"],
        char_end=row["char_end"],
        token_count=row["token_count"],
        text=row["text"],
    )
