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
    nlp = raw["nlp"]
    classification = raw["classification"]

    ceilings = nlp["normalization_ceilings"]
    weights = nlp["composite_weights"]

    return PipelineConfig(
        chunk_size_tokens=pipeline["chunk_size_tokens"],
        overlap_tokens=pipeline["overlap_tokens"],
        input_dir=pipeline["input_dir"],
        database_path=pipeline["database_path"],
        triage_model=triage["model"],
        max_concurrent=triage["max_concurrent"],
        max_retries=triage["max_retries"],
        nlp_conditionality_threshold=nlp["thresholds"]["conditionality"],
        nlp_deontic_threshold=nlp["thresholds"]["deontic"],
        nlp_cross_reference_threshold=nlp["thresholds"]["cross_reference"],
        nlp_jurisdiction_threshold=nlp["thresholds"]["jurisdiction"],
        nlp_ceil_conditionality=ceilings["conditionality"],
        nlp_ceil_deontic=ceilings["deontic"],
        nlp_ceil_cross_reference=ceilings["cross_reference"],
        nlp_ceil_jurisdiction=ceilings["jurisdiction"],
        nlp_weight_conditionality=weights["conditionality"],
        nlp_weight_deontic=weights["deontic"],
        nlp_weight_cross_reference=weights["cross_reference"],
        nlp_weight_jurisdiction=weights["jurisdiction"],
        nlp_composite_discard_threshold=nlp["composite_discard_threshold"],
        nlp_composite_scorer_flag_threshold=nlp["composite_scorer_flag_threshold"],
        classification_model=classification["model"],
        classification_max_concurrent=classification["max_concurrent"],
        classification_max_retries=classification["max_retries"],
    )
