#!/usr/bin/env python3
"""Quick sanity check for spaCy, all 4 scorers, and composite scorer against a sample sentence."""
from __future__ import annotations

import logging

logging.basicConfig(level=logging.DEBUG, format="%(asctime)s %(levelname)s %(message)s")

import spacy

from fema_pipeline.config import load_config
from fema_pipeline.nlp import (
    composite_scorer,
    conditionality_scorer,
    cross_reference_scorer,
    deontic_scorer,
    jurisdiction_scorer,
)

SAMPLE = (
    "Debris removal shall be eligible for Public Assistance funding only if it eliminates "
    "an immediate threat to life, and the local government has legal authority, and FEMA "
    "provides pre-approval in writing pursuant to 44 CFR 206.224 and § 403 of the Stafford Act. "
    "The state may request reimbursement on behalf of the subrecipient."
)

print("\n--- Sample text ---")
print(SAMPLE)
print()

print("Loading en_core_web_sm...")
nlp = spacy.load("en_core_web_sm")
print(f"Loaded. Pipes: {nlp.pipe_names}")

jurisdiction_scorer.build_nlp(nlp)
print(f"After EntityRuler: {nlp.pipe_names}\n")

cond_score, detail = conditionality_scorer.score(SAMPLE, nlp)
print(f"[conditionality]  score={cond_score:.3f}  detail={detail}\n")

deon_score, detail = deontic_scorer.score(SAMPLE, nlp)
print(f"[deontic]         score={deon_score:.3f}  detail={detail}\n")

xref_score, detail = cross_reference_scorer.score(SAMPLE)
print(f"[cross_reference] score={xref_score:.3f}  detail={detail}\n")

juris_score, detail = jurisdiction_scorer.score(SAMPLE, nlp)
print(f"[jurisdiction]    score={juris_score:.3f}  detail={detail}\n")

config = load_config()
raw_scores = {
    conditionality_scorer.SCORER_NAME: cond_score,
    deontic_scorer.SCORER_NAME: deon_score,
    cross_reference_scorer.SCORER_NAME: xref_score,
    jurisdiction_scorer.SCORER_NAME: juris_score,
}
composite, detail = composite_scorer.score(raw_scores, config)
flagged = composite >= config.nlp_composite_discard_threshold
print(f"[composite]      score={composite:.4f}  flagged={flagged}  detail={detail}\n")
