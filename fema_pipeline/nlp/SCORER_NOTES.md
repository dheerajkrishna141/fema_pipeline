# NLP Scorer Design Notes

Caps and weights were calibrated on a single document (stafford-act_2019.pdf).
Re-tune after processing the full corpus by inspecting the `raw` field in the
`detail` JSON column of `nlp_results` to see the true score distribution.

---

## Conditionality Collapse (`conditionality_scorer.py`)

**Formula:** `score = (trigger_count × 1.5) + (max_depth × 0.1)`

**Tuning suggestions:**
- If most chunks hit the cap (raw ≥ 5 frequently), lower the cap or reduce the
  `max_depth` coefficient (0.3) — depth alone shouldn't dominate.
- Consider replacing `max_depth` with `advcl_count` (count of `advcl` dependency
  tokens per sentence) for a more semantically grounded depth signal. A long noun
  phrase gives high depth but zero conditionality.
- Add lemmas to `_TRIGGER_LEMMAS`: `"provided that"`, `"in the event that"`,
  `"notwithstanding"`, `"except when"` — these appear frequently in FEMA docs
  and are high-risk for conditionality collapse.

---

## Deontic Modal (`deontic_scorer.py`)

**Scorer name:** `deontic_modal`

**Formula:** `score = total_modal_weight` (sum of all modal hits × 1.0)

**Uniform weight:** all modal tokens (`shall`, `must`, `will`, `should`, `may`)
and phrases (`is/are encouraged/authorized`) weighted 1.0 each.

Modal Auxiliary Verb patterns are extracted using spaCy's `token.tag_` POS tags and lemmatized to the base form. Captures both deontic hardening (dense strong mandates) and deontic softening (permissive language where obligations are expected). The LLM classification stage determines which direction the tension goes.

**Tuning suggestions:**
- Consider adding a `mixed_modal_flag` to the detail JSON: true when both a
  strong modal (`shall`, `must`) and a weak modal (`may`, `should`) appear in
  the same chunk. This surfaces the classic softening pattern directly to the
  LLM classification prompt without changing the score.
- If deontic scores are uniformly high across all chunks (regulatory text is
  modal-heavy), lower the composite weight from 0.20 to 0.15 and raise
  conditionality or jurisdiction weights instead.

---

## Cross-Reference (`cross_reference_scorer.py`)

**Formula:** `score = (external_count × 1.0) + (internal_count × 0.5)`

**External refs:** `§ N`, `N CFR N.N`, `U.S.C. § N` — weighted 1.0 each
**Internal refs:** `pursuant to`, `as defined in`, `incorporated by reference`,
`see also`, `in accordance with`, `subject to section/§`, `referenced in` —
weighted 0.5 each

**Tuning suggestions:**
- After running more docs, check whether CFR citations cluster in certain
  section types (definitions, eligibility criteria). If so, consider boosting
  external weight to 1.5 for CFR-specific matches.
- Add `"incorporated herein"`, `"as set forth in"`, `"consistent with"` to the
  internal pattern — these appear in FEMA policy documents.
- The current regex does not distinguish self-referential cross-references
  (internal to the same document) from external ones. An improvement would be
  to extract the document name from the chunk metadata and mark intra-document
  refs separately.

---

## Jurisdiction Misattribution (`jurisdiction_scorer.py`)

**Formula:** `score = distinct_tier_count × (distinct_tier_count - 1)`

**Tier map:** federal (FEMA, SBA, HUD), state (state, territory, SLTT),
tribal (tribe, tribal government, Indian tribe), local (local government,
municipality, county, city), applicant (subrecipient, recipient, applicant,
eligible entity)

**Tuning suggestions:**
- The EntityRuler uses simple string patterns. Terms like `"local"` and `"state"`
  are common English words and may produce false positives in non-jurisdictional
  contexts (e.g. "state of repair", "local conditions"). Consider adding
  context patterns using spaCy's token-level pattern syntax to require these
  terms to appear as noun subjects or objects.
- Add `"grantee"`, `"pass-through entity"`, `"direct recipient"` to the
  applicant tier — these appear in newer FEMA guidance documents.
- Consider scoring sentence-level proximity: two tiers in the same sentence
  scores higher than two tiers in adjacent sentences. This would require
  iterating `doc.sents` and collecting entities per sentence.

---

## Temporal (`temporal_scorer.py`)

**Formula:** `score = num_time_spans + deadline_phrases + phase_terms`

**Signal 1 — NUM + time unit (spaCy):** any token with `pos_ == "NUM"` immediately
followed by a time unit lemma (`day`, `week`, `month`, `year`, `hour`, `minute`).
Catches both digit form (`30 days`) and word form (`thirty days`).

**Signal 2 — Deadline phrases (regex):** fixed constructions like `no later than`,
`prior to`, `upon declaration/approval/closeout`, `within N days of`,
`following the disaster`, etc.

**Signal 3 — Phase terms (regex):** FEMA operational phase vocabulary:
`incident period`, `performance period`, `emergency declaration`, `closeout`,
`recovery phase`, `post-disaster`, `period of availability`, etc.

**Threshold:** 1.0 — any single hit flags the chunk. Cast wide first; tune upward
after inspecting the corpus distribution.

**Tuning suggestions:**
- If too many non-gating mentions of phase terms are flagging (e.g. definitional
  chunks like "the incident period is defined as..."), add a dependency check:
  require the phase term to be governed by a temporal preposition (`during`,
  `within`, `after`) before counting it.
- Extend `_PHASE_PATTERN` with terms found in newly added documents.

---

## Specificity (`specificity_scorer.py`)

**Formula:** `score = numeric_hits + identifier_hits + specificity_gap_hits`

**Signal 1 — Numeric thresholds (regex):** dollar amounts, percentages, word-form
percents, measurements with units (`square feet`, `acres`, `dwelling units`), and
bounded expressions (`not to exceed $X`, `at least N%`).

**Signal 2 — Technical identifiers (regex):** FEMA form numbers, SF- forms, OMB
control numbers, program acronyms (`BRIC`, `HMGP`, `NFIP`, `CDBG-DR`), category
designators (`Category A–G`), engineering standards (`ASCE 7`, `IBC`), and
Stafford Act section references.

**Signal 3 — Specificity gap phrases (regex with negative lookahead):** presupposing
language that implies a precise value exists but doesn't state it: `shall not
exceed` (only when NOT followed by `$`, a digit, or `§`), `as determined by`,
`as established in`, `applicable threshold/limit/rate`, `current published rates`,
etc. The negative lookahead excludes cases where the phrase is immediately resolved
by a numeric value or citation — those are self-contained and captured by Signal 1
or `cross_reference_scorer`.

**Threshold:** 1.0 — any single hit flags the chunk. Regulatory text is
number-dense so expect high flag rates; tune upward after corpus inspection.

**Tuning suggestions:**
- If numeric_hits dominate and most chunks flag on Signal 1 alone, raise the
  threshold to 2.0 or 3.0 to require denser specificity signals.
- Signal 3 gap phrases are the highest-precision signal for the actual
  hallucination failure mode — consider weighting them higher once you have
  corpus data to calibrate against.

---

## NLP Coverage

All six vulnerability classes now have NLP scorer proxies:

| Vulnerability Class             | NLP Scorer Proxy        |
|---------------------------------|-------------------------|
| conditionality_collapse         | conditionality_scorer   |
| jurisdiction_misattribution     | jurisdiction_scorer     |
| cross_reference_overconfidence  | cross_reference_scorer  |
| deontic_softening               | deontic_scorer          |
| temporal_reasoning_failure      | temporal_scorer         |
| hallucination_specificity       | specificity_scorer      |
