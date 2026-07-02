from __future__ import annotations

from pathlib import Path

import yaml
from dotenv import load_dotenv

from fema_pipeline.models import PipelineConfig


def load_config(config_path: Path | None = None) -> PipelineConfig:
    load_dotenv()

    resolved = config_path or Path(__file__).parent.parent / "config.yaml"
    with resolved.open() as f:
        raw = yaml.safe_load(f)

    pipeline = raw["pipeline"]
    triage = raw["triage"]

    return PipelineConfig(
        chunk_size_tokens=pipeline["chunk_size_tokens"],
        overlap_tokens=pipeline["overlap_tokens"],
        input_dir=pipeline["input_dir"],
        database_path=pipeline["database_path"],
        triage_model=triage["model"],
        max_concurrent=triage["max_concurrent"],
        max_retries=triage["max_retries"],
    )
