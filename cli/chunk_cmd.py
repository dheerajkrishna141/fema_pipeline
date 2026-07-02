from __future__ import annotations

from pathlib import Path

import typer

from fema_pipeline.chunking.chunking_service import process_pdf
from fema_pipeline.config import load_config
from fema_pipeline.db import open_connection, run_migrations

app = typer.Typer()


@app.command()
def chunk(
    pdf_path: Path = typer.Argument(..., help="Path to the PDF file to chunk."),
    config_path: Path = typer.Option(None, "--config", "-c", help="Path to config.yaml."),
) -> None:
    """Extract and chunk a single PDF into the pipeline database."""
    if not pdf_path.exists():
        typer.echo(f"Error: file not found: {pdf_path}", err=True)
        raise typer.Exit(1)

    config = load_config(config_path)
    conn = open_connection(config.database_path)
    run_migrations(conn)

    typer.echo(f"Processing: {pdf_path.name}")
    inserted = process_pdf(pdf_path, config, conn)

    if inserted == 0:
        typer.echo(f"Skipped: {pdf_path.name} is already in the database.")
    else:
        typer.echo(f"Done: inserted {inserted} chunks from {pdf_path.name}.")
