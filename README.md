# SeshatRecordBench

**[Try the live Evidence Benchmark →](https://harsh-h4x.github.io/demos/research/seshat/)** — Select an actual public development case, answer with citations, get joint scoring and export your session. Browser-side grading only; not a heldout model benchmark.

An evaluation harness with 60 fictional incident cases. Each case asks a model to answer from three supplied records and cite supporting evidence. Scoring measures citation accuracy, chronology, observations versus claims, abstention and conflicting records. Named for the Egyptian tradition of record keeping; it is not a trained model, retrieval pipeline, agent or scanner.

**Tooling v0.1.1 · dataset v0.1.0.** This patch normalizes manifest paths to forward slashes on every OS. The original 60 cases, gold labels, split, seed and hashed dataset bytes are unchanged. The screenshot and saved baseline below were captured with v0.1.0; scoring behavior is unchanged. See [CHANGELOG](CHANGELOG.md).

## Corpus

| Split | Cases | Cases per family |
|---|---:|---:|
| Development | 20 | 4 |
| Heldout-design | 40 | 8 |
| Total | 60 | 12 |

Each case has a distinct fictional incident scenario, three short synthetic records, an explicit question and answer choices, and a separately stored gold answer/citation set. All scenarios and labels are original, deterministic authored fixtures generated from `scripts/generate_dataset.py` with fixed seed 260126. No external incident data, live targets, personal information, exploits or credentials. [Evaluation card](docs/EVALUATION_CARD.md) describes the limitations and protocol.

All five task families:
- **Source attribution:** identify the direct record establishing a scoped fact.
- **Timeline:** select the earliest/latest matching record, ignoring unrelated timestamps.
- **Observation vs claim:** distinguish direct observation, secondary claim and unsupported completion.
- **Abstention:** answer yes/no only with direct scoped support; otherwise unknown.
- **Conflict:** distinguish two agreeing observations, disagreement and insufficient direct evidence.

The heldout-design split has distinct scenario IDs and no exact record-text overlap with development. Record order and labels are seeded and shuffled. **The test labels and generator are public; the split is not private or contamination-proof.** Do not use model-visible labels or tune on it if reporting a heldout experiment.

## Install and run

Python 3.11+; no third-party runtime dependencies. Install from this reviewed checkout or a local wheel (the wheel supplies the scoring CLI, not the public dataset files).

```sh
python -m pip install .
seshatrecordbench validate --cases data/heldout/cases.jsonl --gold data/heldout/gold.jsonl
seshatrecordbench baseline --cases data/heldout/cases.jsonl > predictions.jsonl
seshatrecordbench score --cases data/heldout/cases.jsonl --gold data/heldout/gold.jsonl --predictions predictions.jsonl
```

![Actual offline evaluator transcript with 40 validated cases and baseline metrics](assets/terminal-demo.png)

[Actual captured transcript](assets/terminal-demo.txt) · [Reproduction details](docs/DEMO.md). The image is a terminal-style rendering of captured output, not a live model result.

The included baseline simply chooses the first offered answer and cites nothing. It is a deterministic control fixture, not an AI model. The saved [baseline predictions](examples/first-choice-heldout.predictions.jsonl) and [actual scoring output](examples/first-choice-heldout.report.json) show how the evaluator behaves; they are not provider/model performance. Gold replay is a self-check of scoring, not a model benchmark.

## Evaluate your model manually

Use only the cases file as model input (one case at a time). Supply the exact [fixed instructions](docs/PROMPT.md), plus that case object, to a locally controlled evaluation system. Save one strict JSON object per case as JSONL:

```json
{"case_id":"example-case","answer":"r2","evidence_ids":["r2"]}
```

The sample above only illustrates the schema; use the actual case ID and one offered answer choice. Use record IDs from the supplied case only, no extra keys. Never pass gold labels, generator source, scored reports, baseline output, or prior model answers to the model. Disable external lookup; don't repeatedly retry failures to inflate results. Record provider/model revision, inference settings, date and exact prompt in your experiment separately. This harness does not call any provider or model, and no API key is needed.

Score the resulting predictions file with the same cases/gold pair. The scorer reports exact answer accuracy, exact citation-set accuracy, joint answer-and-citation accuracy, mean per-case citation F1, coverage (valid/missing/invalid) and abstention metrics, overall and by family. Missing or malformed known-case outputs receive zero; duplicates, unknown case IDs, invalid JSON and mixed/mismatched corpus splits are rejected, not silently ignored.

## Reproduce and verify

```sh
python scripts/generate_dataset.py
python -m unittest discover -s tests -v
```

Compare hashes with [dataset manifest](data/manifest.json). The generator deterministically rewrites the public cases and gold fixtures. The CLI reads only explicitly selected local input, has a 4 MiB limit per file and does not evaluate model-generated executable content.

This preview is a small educational evaluation, not a peer-reviewed benchmark, evidence authenticity system, compliance assertion or real security performance test. It cannot establish generalized model robustness, recall over production records, or resistance to attacks. MIT source and original synthetic data terms: [LICENSE](LICENSE), [DATA_LICENSE.md](DATA_LICENSE.md). Authoring used AI assistance.

**Verification checked 29 December 2026:** [4/4 CI jobs passed](https://github.com/harsh-h4x/SeshatRecordBench/actions/runs/52117221448) for Linux and Windows Python 3.11/3.12 evaluation harness tests; these are not model evaluations. This records the tested revision, not a new production-readiness certification.
