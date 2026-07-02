from __future__ import annotations

import typer

from cli.chunk_cmd import app as chunk_app
from cli.triage_cmd import app as triage_app

app = typer.Typer(
    name="fema",
    help="FEMA document processing pipeline for AI vulnerability research.",
    no_args_is_help=True,
)

app.add_typer(chunk_app, name="chunk")
app.add_typer(triage_app, name="triage")
