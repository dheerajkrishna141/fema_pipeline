#!/usr/bin/env python3
"""Quick sanity check for spaCy and all 4 scorers against a sample sentence."""
from __future__ import annotations

import logging

logging.basicConfig(level=logging.DEBUG, format="%(asctime)s %(levelname)s %(message)s")

import spacy

from fema_pipeline.nlp import (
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

score, detail = conditionality_scorer.score(SAMPLE, nlp)
print(f"[conditionality] score={score:.3f}  detail={detail}\n")

score, detail = deontic_scorer.score(SAMPLE, nlp)
print(f"[deontic]        score={score:.3f}  detail={detail}\n")

score, detail = cross_reference_scorer.score(SAMPLE)
print(f"[cross_reference] score={score:.3f}  detail={detail}\n")

score, detail = jurisdiction_scorer.score(SAMPLE, nlp)
print(f"[jurisdiction]   score={score:.3f}  detail={detail}\n")
