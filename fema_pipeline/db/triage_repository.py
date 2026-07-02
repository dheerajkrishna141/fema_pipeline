from __future__ import annotations

import sqlite3

from fema_pipeline.models import TriageResult


def get_unprocessed_chunk_ids(conn: sqlite3.Connection) -> list[int]:
    rows = conn.execute(
        """
        SELECT c.id
        FROM chunks c
        LEFT JOIN triage_results tr ON tr.chunk_id = c.id
        WHERE tr.chunk_id IS NULL
        ORDER BY c.id ASC
        """
    ).fetchall()
    return [row["id"] for row in rows]


def get_chunk_text_by_id(conn: sqlite3.Connection, chunk_id: int) -> str:
    row = conn.execute(
        "SELECT text FROM chunks WHERE id = ?", (chunk_id,)
    ).fetchone()
    if row is None:
        raise ValueError(f"No chunk found with id={chunk_id}")
    return str(row["text"])


def insert_triage_result(conn: sqlite3.Connection, result: TriageResult) -> None:
    conn.execute(
        """
        INSERT INTO triage_results (chunk_id, is_relevant, model_used, raw_response)
        VALUES (?, ?, ?, ?)
        """,
        (
            result.chunk_id,
            1 if result.is_relevant else 0,
            result.model_used,
            result.raw_response,
        ),
    )
    conn.commit()


def get_triage_stats(conn: sqlite3.Connection) -> dict[str, int]:
    row = conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(is_relevant) AS relevant,
            COUNT(*) - SUM(is_relevant) AS discarded
        FROM triage_results
        """
    ).fetchone()
    return {
        "total": row["total"] or 0,
        "relevant": row["relevant"] or 0,
        "discarded": row["discarded"] or 0,
    }
