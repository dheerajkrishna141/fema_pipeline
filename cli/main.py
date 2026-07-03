from __future__ import annotations

from pathlib import Path

import typer

from fema_pipeline.chunking.chunking_service import process_pdf
from fema_pipeline.config import load_config
from fema_pipeline.db import open_connection, run_migrations

app = typer.Typer(
    name="fema",
    help="FEMA document processing pipeline for AI vulnerability research.",
    no_args_is_help=True,
)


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


@app.command()
def triage(
    config_path: Path = typer.Option(None, "--config", "-c", help="Path to config.yaml."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable debug logging."),
) -> None:
    """Run LLM triage on all unprocessed chunks in the database."""
    import asyncio
    import logging

    from fema_pipeline.triage import run_triage

    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    config = load_config(config_path)
    conn = open_connection(config.database_path)
    run_migrations(conn)

    typer.echo(f"Running triage with model={config.triage_model}, concurrency={config.max_concurrent}")
    total, relevant = asyncio.run(run_triage(config, conn))
    typer.echo(f"Triage complete: {relevant}/{total} chunks marked relevant.")


@app.command()
def nlp(
    config_path: Path = typer.Option(None, "--config", "-c", help="Path to config.yaml."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable debug logging."),
) -> None:
    """Run NLP scoring on all triage-relevant, unscored chunks."""
    import logging

    from fema_pipeline.nlp.nlp_service import run_nlp

    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    config = load_config(config_path)
    conn = open_connection(config.database_path)
    run_migrations(conn)

    typer.echo("Running NLP scoring pass...")
    stats = run_nlp(config, conn)

    for scorer_name, counts in stats.items():
        typer.echo(f"  {scorer_name}: {counts['flagged']}/{counts['total']} chunks flagged")


@app.command()
def classify(
    config_path: Path = typer.Option(None, "--config", "-c", help="Path to config.yaml."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable debug logging."),
) -> None:
    """Run LLM classification on NLP-flagged chunks to assign vulnerability classes."""
    import asyncio
    import logging

    from fema_pipeline.classification.classification_service import run_classification

    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    config = load_config(config_path)
    conn = open_connection(config.database_path)
    run_migrations(conn)

    typer.echo(
        f"Running classification with model={config.classification_model}, "
        f"concurrency={config.classification_max_concurrent}"
    )
    stats = asyncio.run(run_classification(config, conn))

    if not stats:
        typer.echo("No chunks classified.")
        return

    typer.echo("Classification complete:")
    for vuln_class, count in stats.items():
        typer.echo(f"  {vuln_class}: {count}")
