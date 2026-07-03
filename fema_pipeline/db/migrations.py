from __future__ import annotations

import sqlite3


def run_migrations(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS chunks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            source_doc  TEXT    NOT NULL,
            page_number INTEGER NOT NULL,
            chunk_index INTEGER NOT NULL,
            char_start  INTEGER NOT NULL,
            char_end    INTEGER NOT NULL,
            token_count INTEGER NOT NULL,
            text        TEXT    NOT NULL,
            created_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        );

        CREATE UNIQUE INDEX IF NOT EXISTS idx_chunks_source_index
            ON chunks (source_doc, chunk_index);

        CREATE INDEX IF NOT EXISTS idx_chunks_source_doc
            ON chunks (source_doc);

        CREATE TABLE IF NOT EXISTS triage_results (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            chunk_id         INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
            is_relevant      INTEGER NOT NULL CHECK (is_relevant IN (0, 1)),
            model_used       TEXT    NOT NULL,
            triage_timestamp TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            raw_response     TEXT    NOT NULL
        );

        CREATE UNIQUE INDEX IF NOT EXISTS idx_triage_chunk_id
            ON triage_results (chunk_id);

        CREATE TABLE IF NOT EXISTS nlp_results (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            chunk_id INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
            scorer   TEXT    NOT NULL,
            score    REAL    NOT NULL,
            flagged  INTEGER NOT NULL CHECK (flagged IN (0, 1)),
            detail   TEXT
        );

        CREATE UNIQUE INDEX IF NOT EXISTS uq_nlp_chunk_scorer
            ON nlp_results (chunk_id, scorer);

        CREATE TABLE IF NOT EXISTS classification_results (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            chunk_id            INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
            model_used          TEXT    NOT NULL,
            vulnerability_class TEXT    NOT NULL,
            confidence          REAL    NOT NULL,
            explanation         TEXT    NOT NULL,
            scenario_question   TEXT    NOT NULL,
            scenario_quote      TEXT    NOT NULL,
            raw_response        TEXT    NOT NULL,
            classified_at       TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        );

        CREATE UNIQUE INDEX IF NOT EXISTS uq_classification_chunk_id
            ON classification_results (chunk_id);
    """)
    conn.commit()
