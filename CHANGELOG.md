# Changelog

## 0.1.1 — tooling portability patch

- Generate dataset manifest keys using repository-relative POSIX paths, including on Windows.
- Add a targeted regression test using PureWindowsPath and PurePosixPath. This simulates path semantics only; it is not a native Windows test.
- Run all existing CI matrix jobs independently so one failure does not cancel another.
- Preserve dataset version 0.1.0, all 60 cases and gold labels, case/split semantics, seed, exact JSONL bytes and manifest SHA-256. Scorer logic and baseline results are unchanged. This corrects tooling reproducibility; it is not a dataset revision.

## 0.1.0

Initial original synthetic incident-record corpus, exact scorer, offline control baseline, development and heldout-design split. No actual model performance asserted.
