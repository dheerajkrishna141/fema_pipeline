# NLP Scorer Design Notes

Caps and weights were calibrated on a single document (stafford-act_2019.pdf).
Re-tune after processing the full corpus by inspecting the `raw` field in the
`detail` JSON column of `nlp_results` to see the true score distribution.

---

## Conditionality Collapse (`conditionality_scorer.py`)

**Formula:** `raw = (trigger_count × 1.0) + (max_depth × 0.3)`, cap = 5.0

**Current cap:** 5.0 — based on the observation that 3–4 trigger words in a
512-token chunk is already a very dense conditionality signal.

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

**Formula:** `score = min(total_modal_weight, cap)`, cap = 3.0

**Uniform weight:** all modal tokens (`shall`, `must`, `will`, `should`, `may`)
and phrases (`is/are encouraged/authorized`) weighted 1.0 each.

Modal Auxiliary Verb patterns are extracted using spaCy's `token.tag_` POS tags and lemmatized to the base form. Captures both deontic hardening (dense strong mandates) and deontic softening (permissive language where obligations are expected). The LLM classification stage determines which direction the tension goes.

**Current cap:** 3.0 — three modal hits in a 512-token chunk is a meaningful
density signal. Enumeration sections with many modals will hit the cap and are
genuinely high-signal.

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

**Formula:** `raw = (external_count × 1.0) + (internal_count × 0.5)`, cap = 6.0

**External refs:** `§ N`, `N CFR N.N`, `U.S.C. § N` — weighted 1.0 each
**Internal refs:** `pursuant to`, `as defined in`, `incorporated by reference`,
`see also`, `in accordance with`, `subject to section/§`, `referenced in` —
weighted 0.5 each

**Current cap:** 6.0 — based on 2 external + 4 internal or 6 external being a
saturating reference density for a 512-token chunk.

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

**Formula:** `raw = distinct_tier_count × (distinct_tier_count - 1)`, cap = 6.0

**Tier map:** federal (FEMA, SBA, HUD), state (state, territory, SLTT),
tribal (tribe, tribal government, Indian tribe), local (local government,
municipality, county, city), applicant (subrecipient, recipient, applicant,
eligible entity)

**Current cap:** 6.0 — 3 distinct tiers produce raw=6, which is already a very
strong jurisdiction mixing signal. 4 tiers would give raw=12, well above cap.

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

## Composite Score (`composite_scorer.py`)

**Formula:** weighted sum of normalized individual scores (each capped at
scorer ceiling then divided by ceiling to produce 0–1).

**Current weights:** conditionality=0.35, deontic=0.20, cross_reference=0.25,
jurisdiction=0.20

**Discard threshold:** 0.15 — chunks below this are not forwarded to the LLM
classification pass. Chosen conservatively; tune upward if too many low-signal
chunks are passing through.

**Scorer flag threshold:** 0.40 normalized — a scorer above this is listed in
`flagged_scorers` in the detail JSON, which will be used as a hint in the LLM
classification prompt.

**Tuning suggestions:**
- After running the full corpus, plot the histogram of composite scores. If the
  distribution is bimodal, the discard threshold should sit in the valley.
- If conditionality dominates (high weight + high raw scores), consider dropping
  its weight to 0.25 and redistributing to jurisdiction (0.25) which is more
  discriminating across FEMA docs.
- The `flagged_scorers` list in the composite detail JSON is the intended input
  to the LLM classification prompt — it tells the model which vulnerability
  classes to focus on rather than running a full 6-class prompt on every chunk.

---

## NLP Coverage Gap

The NLP engine only provides signal for 4 of the 6 vulnerability classes:

| Vulnerability Class             | NLP Scorer Proxy        |
|---------------------------------|-------------------------|
| conditionality_collapse         | conditionality_scorer   |
| jurisdiction_misattribution     | jurisdiction_scorer     |
| cross_reference_overconfidence  | cross_reference_scorer  |
| deontic_softening               | deontic_scorer          |
| temporal_reasoning_failure      | **none**                |
| hallucination_specificity       | **none**                |

**Consequence:** Chunks that are only vulnerable to `temporal_reasoning_failure`
or `hallucination_specificity` may score below the composite discard threshold
and never reach the LLM classification pass. This is a known blind spot.

**Mitigation options (not yet implemented):**
- Add a temporal scorer: regex for date/deadline patterns (`within \d+ days`,
  `prior to`, `following the`, `upon declaration`) weighted similarly to
  cross_reference.
- Add a specificity scorer: detect numeric thresholds, dollar amounts, percentages,
  named programs, and form numbers via regex. A high density of these in a chunk
  signals hallucination risk under direct questions.
- Until those scorers are added, the LLM classification prompt instructs the model
  to always evaluate these two classes regardless of NLP signals, but chunks that
  are *only* vulnerable to them may be discarded before reaching the LLM.
