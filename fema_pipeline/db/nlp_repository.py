from __future__ import annotations

import sqlite3

from fema_pipeline.models import NlpResult


def get_unscored_relevant_chunk_ids(conn: sqlite3.Connection, scorer: str) -> list[int]:
    """Return IDs of relevant chunks not yet scored by the given scorer."""
    rows = conn.execute(
        """
        SELECT tr.chunk_id
        FROM triage_results tr
        LEFT JOIN nlp_results nr ON nr.chunk_id = tr.chunk_id AND nr.scorer = ?
        WHERE tr.is_relevant = 1
          AND nr.chunk_id IS NULL
        ORDER BY tr.chunk_id ASC
        """,
        (scorer,),
    ).fetchall()
    return [row["chunk_id"] for row in rows]


def get_chunk_text_by_id(conn: sqlite3.Connection, chunk_id: int) -> str:
    row = conn.execute(
        "SELECT text FROM chunks WHERE id = ?", (chunk_id,)
    ).fetchone()
    if row is None:
        raise ValueError(f"No chunk found with id={chunk_id}")
    return str(row["text"])


def insert_nlp_result(conn: sqlite3.Connection, result: NlpResult) -> None:
    conn.execute(
        """
        INSERT INTO nlp_results (chunk_id, scorer, score, flagged, detail)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            result.chunk_id,
            result.scorer,
            result.score,
            1 if result.flagged else 0,
            result.detail,
        ),
    )
    conn.commit()


def get_scorer_scores_for_chunk(conn: sqlite3.Connection, chunk_id: int) -> dict[str, float]:
    """Return {scorer_name: score} for all individual scorer rows for a chunk."""
    rows = conn.execute(
        """
        SELECT scorer, score FROM nlp_results
        WHERE chunk_id = ? AND scorer != 'composite'
        """,
        (chunk_id,),
    ).fetchall()
    return {row["scorer"]: row["score"] for row in rows}


def get_nlp_stats(conn: sqlite3.Connection) -> dict[str, dict[str, int]]:
    rows = conn.execute(
        """
        SELECT scorer, COUNT(*) AS total, SUM(flagged) AS flagged
        FROM nlp_results
        GROUP BY scorer
        ORDER BY scorer
        """
    ).fetchall()
    return {
        row["scorer"]: {"total": row["total"], "flagged": row["flagged"] or 0}
        for row in rows
    }
