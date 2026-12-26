# Local evaluator demo

The screenshot is a terminal-style rendering of actual output from a clean local installed wheel, Python 3.12.16, Linux. It is not a live model or desktop recording. The evaluator first validates 40 heldout-design case/gold pairs; it then creates first-choice predictions and scores those. This intentionally trivial baseline is not a model.

Repeat after installing the package from a local reviewed wheel:

```sh
seshatrecordbench validate --cases data/heldout/cases.jsonl --gold data/heldout/gold.jsonl
seshatrecordbench baseline --cases data/heldout/cases.jsonl > predictions.jsonl
seshatrecordbench score --cases data/heldout/cases.jsonl --gold data/heldout/gold.jsonl --predictions predictions.jsonl > report.json
python -m unittest discover -s tests -v
```

The transcript abbreviates the score command and prints selected metrics from the actual report JSON. All 40 outputs were structurally valid; 12/40 answers correct (30%), 5/40 exact citation sets (12.5%), 0/40 joint (0%). The mean evidence F1 was 0.125. All 23 tests passed locally. The saved baseline files were independently recomputed during installed-wheel verification and compared byte-for-byte. No provider model, credential or external event source was used.
