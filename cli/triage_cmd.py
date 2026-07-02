from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import typer

from fema_pipeline.config import load_config
from fema_pipeline.db import open_connection, run_migrations
from fema_pipeline.triage import run_triage

app = typer.Typer()


@app.command()
def triage(
    config_path: Path = typer.Option(None, "--config", "-c", help="Path to config.yaml."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable debug logging."),
) -> None:
    """Run LLM triage on all unprocessed chunks in the database."""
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
