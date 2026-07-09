from __future__ import annotations

import sqlite3

from fema_pipeline.models import ClassificationResult


def get_unclassified_nlp_flagged_chunk_ids(conn: sqlite3.Connection) -> list[int]:
    """Return chunk IDs where any individual NLP scorer flagged, with no classification yet."""
    rows = conn.execute(
        """
        SELECT DISTINCT nr.chunk_id
        FROM nlp_results nr
        LEFT JOIN classification_results cr ON cr.chunk_id = nr.chunk_id
        WHERE nr.flagged = 1
          AND cr.chunk_id IS NULL
        ORDER BY nr.chunk_id ASC
        """
    ).fetchall()
    return [row["chunk_id"] for row in rows]


def get_chunk_with_flagged_scorers(
    conn: sqlite3.Connection, chunk_id: int
) -> tuple[str, list[str]]:
    """Return (chunk_text, flagged_scorer_names) for a chunk."""
    text_row = conn.execute(
        "SELECT text FROM chunks WHERE id = ?", (chunk_id,)
    ).fetchone()
    if text_row is None:
        raise ValueError(f"No chunk found with id={chunk_id}")
    scorer_rows = conn.execute(
        """
        SELECT scorer FROM nlp_results
        WHERE chunk_id = ? AND flagged = 1
        ORDER BY scorer ASC
        """,
        (chunk_id,),
    ).fetchall()
    flagged_scorers = [row["scorer"] for row in scorer_rows]
    return str(text_row["text"]), flagged_scorers


def insert_classification_result(
    conn: sqlite3.Connection, result: ClassificationResult
) -> None:
    conn.execute(
        """
        INSERT INTO classification_results
            (chunk_id, model_used, vulnerability_class, confidence, explanation,
             scenario_question, scenario_quote, raw_response)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            result.chunk_id,
            result.model_used,
            result.vulnerability_class,
            result.confidence,
            result.explanation,
            result.scenario_question,
            result.scenario_quote,
            result.raw_response,
        ),
    )
    conn.commit()


def get_classification_stats(conn: sqlite3.Connection) -> dict[str, int]:
    """Return count per vulnerability class."""
    rows = conn.execute(
        """
        SELECT vulnerability_class, COUNT(*) AS cnt
        FROM classification_results
        GROUP BY vulnerability_class
        ORDER BY cnt DESC
        """
    ).fetchall()
    return {row["vulnerability_class"]: row["cnt"] for row in rows}
