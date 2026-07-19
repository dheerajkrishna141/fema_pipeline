#!/usr/bin/env python3
"""
Export pipeline database tables to CSV files for inspection.

Usage:
    uv run python scripts/export_db.py
    uv run python scripts/export_db.py --db data/pipeline.db --out exports/
"""
from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

import typer

app = typer.Typer()


def _export_table(conn: sqlite3.Connection, table: str, output_path: Path) -> int:
    rows = conn.execute(f"SELECT * FROM {table}").fetchall()  # noqa: S608
    if not rows:
        return 0
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(rows[0].keys())
        writer.writerows(rows)
    return len(rows)


@app.command()
def export(
    db: Path = typer.Option(Path("data/pipeline.db"), "--db", help="Path to pipeline.db"),
    out: Path = typer.Option(Path("exports"), "--out", help="Output directory for CSV files"),
) -> None:
    """Export all pipeline tables to CSV files."""
    if not db.exists():
        typer.echo(f"Database not found: {db}", err=True)
        raise typer.Exit(1)

    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row

    tables = {
        "chunks": out / "chunks.csv",
        "classification_results": out / "classification_results.csv",
    }

    for table, path in tables.items():
        count = _export_table(conn, table, path)
        typer.echo(f"Exported {count} rows from '{table}' → {path}")

    typer.echo("Done.")


if __name__ == "__main__":
    app()
