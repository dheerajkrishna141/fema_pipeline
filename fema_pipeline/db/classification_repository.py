from __future__ import annotations

import json
import sqlite3

from fema_pipeline.models import ClassificationResult


def get_unclassified_composite_flagged_chunk_ids(conn: sqlite3.Connection) -> list[int]:
    """Return chunk IDs that passed the composite NLP threshold but have no classification yet."""
    rows = conn.execute(
        """
        SELECT nr.chunk_id
        FROM nlp_results nr
        LEFT JOIN classification_results cr ON cr.chunk_id = nr.chunk_id
        WHERE nr.scorer = 'composite'
          AND nr.flagged = 1
          AND cr.chunk_id IS NULL
        ORDER BY nr.chunk_id ASC
        """
    ).fetchall()
    return [row["chunk_id"] for row in rows]


def get_chunk_with_composite_detail(
    conn: sqlite3.Connection, chunk_id: int
) -> tuple[str, list[str]]:
    """Return (chunk_text, flagged_scorers) for a chunk. Parses flagged_scorers from composite detail JSON."""
    row = conn.execute(
        """
        SELECT c.text, nr.detail
        FROM chunks c
        JOIN nlp_results nr ON nr.chunk_id = c.id AND nr.scorer = 'composite'
        WHERE c.id = ?
        """,
        (chunk_id,),
    ).fetchone()
    if row is None:
        raise ValueError(f"No composite NLP result found for chunk_id={chunk_id}")
    detail = json.loads(row["detail"]) if row["detail"] else {}
    flagged_scorers: list[str] = detail.get("flagged_scorers", [])
    return str(row["text"]), flagged_scorers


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
