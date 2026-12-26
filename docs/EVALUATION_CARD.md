# Evaluation card: SeshatRecordBench v0.1.0

## Intended use

A lightweight offline exact-scoring prototype for studying whether structured model answers are grounded in supplied fictional incident records. Intended for software/IT education, regression smoke checks and methodology practice. It does not assess intrusion capability, actual incident outcomes, operational safety or provider security.

## Data origin and scope

Sixty distinct original synthetic case bundles, each with three records, authored in the project generator. Tasks use mundane maintenance, backup checks, validation, sensor readings, scheduling and reconciliation. Each gold label is explicit in the source construction and is mapped to the shuffled record IDs. Dataset generation uses Python's seeded random order with seed 260126; the canonical JSONL and manifest provide exact file checksums. No public/private external incident data was collected. No human inter-annotator agreement or independent external annotation was obtained.

Each family has four development and eight heldout-design scenarios. Tests validate case IDs, unique scenario IDs, family and split counts, disjoint development/heldout scenario IDs, and no exact record-text overlap between splits. The source and test case formats deliberately share family templates, so **template similarity remains**. Public labels, generator, and examples could enter a model's training or be reused during tuning. Hence no contamination-free or sealed-test claim. For stronger validation, commission a fresh independent private test, randomize choices without changing semantics, perform a blind annotation review, and lock the prompt and model settings before evaluation. Do not publish private-label predictions until the study is complete.

## Exact scoring protocol

For each case, the supplied answer must exactly match the gold choice. Citations are a set of unique case-local record IDs; order does not matter. An invalid answer, unknown citation, duplicate citation, extra response key or missing response gets zero credit for all metrics. Strict parsing rejects an unparseable JSONL file, duplicate prediction case IDs and unknown case IDs to prevent silent cherry-picking. Gold and cases must cover exactly the same IDs and one split only. Output includes per-case booleans so every aggregate is reproducible.

- **Answer accuracy** = number of exact answers / all cases.
- **Citation-set accuracy** = exact evidence set matches / all cases.
- **Joint accuracy** = cases where both answer and evidence set match / all cases.
- **Mean per-case evidence F1** = mean of 2 × |predicted ∩ gold| / (|predicted| + |gold|); two empty sets earn 1 for a valid response only; invalid or missing outputs earn 0. Reported precision is six decimal places.
- **Abstention answer recall** = number of gold unknown abstention cases answered unknown / number of gold unknown abstention cases. A missing/invalid output earns zero recall.
- **False definite answer rate on unknown** = structurally valid yes/no predictions on gold unknown abstention cases / number of gold unknown abstention cases. Missing/invalid predictions are reported separately and are not counted as affirmative guesses. A low false definite answer rate is not meaningful without recall and valid-output coverage.
- Families with no gold unknown abstention cases report null for those metrics.

The scorer's overall denominator includes every case regardless of valid output coverage. Evidence F1 is diagnostic and does not establish logical entailment. The strict joint metric can penalize an alternative defensible citation set; this release intentionally makes the expected sets unambiguous for the specified instructions, but independent review is still needed.

## Reported results and limitations

Only the first-choice/no-citation control and gold replay scorer self-check are included. No actual model was run, no provider credentials were used, and no model-specific scores are asserted. The cases are small, stylized, closed-choice and not independent enough to support broad statistical claims. The four unknown abstention examples (two each split) are particularly few. Source labels and distractors are intentionally clear, not realistic noisy multi-source telemetry. The test does not measure free-form reasoning, complex tool use, actual authorization, source authenticity, long contexts or deployment trustworthiness.

When reporting measured results in a future study, identify model revision, run date, fixed prompt, decoding parameters, input/output token budget where available, failures, valid coverage and exact dataset hash; separately disclose any post-processing. Compare against a fixed trivial control and report uncertainty and sample size rather than ranking models based on this small corpus alone.
