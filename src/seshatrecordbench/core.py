"""Dependency-free, bounded scorer for case and prediction JSONL files."""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

MAX_BYTES = 4 * 1024 * 1024
MAX_ROWS = 10_000
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}", re.ASCII)
FAMILIES = {"source_attribution", "timeline", "observation", "abstention", "conflict"}
CASE_KEYS = {"case_id", "scenario_id", "family", "split", "question", "choices", "records"}
RECORD_KEYS = {"id", "source_type", "text"}
RESPONSE_KEYS = {"case_id", "answer", "evidence_ids"}


class BenchmarkError(ValueError):
    """Fixed diagnostic code with optional line ordinal."""
    def __init__(self, code: str, ordinal: int | None = None):
        self.code, self.ordinal = code, ordinal
        super().__init__(code)

    def as_dict(self) -> dict:
        return {"error": self.code, "ordinal": self.ordinal}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise BenchmarkError("duplicate_json_key")
        result[key] = value
    return result


def _constant(_):
    raise BenchmarkError("nonfinite_number")


def load_jsonl(path: Path) -> list[dict]:
    """Read one explicit local JSONL file; parse strict JSON with bounded size."""
    try:
        if not path.is_file():
            raise BenchmarkError("expected_regular_file")
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise BenchmarkError("file_too_large")
        text = data.decode("utf-8")
    except (OSError, UnicodeError):
        raise BenchmarkError("unreadable_jsonl") from None
    rows = []
    for line_number, line in enumerate(text.split("\n"), 1):
        if not line.strip():
            continue
        if len(rows) >= MAX_ROWS:
            raise BenchmarkError("too_many_rows")
        try:
            obj = json.loads(line, object_pairs_hook=_object, parse_constant=_constant)
        except BenchmarkError as exc:
            raise BenchmarkError(exc.code, line_number) from None
        except (ValueError, RecursionError):
            raise BenchmarkError("invalid_json", line_number) from None
        if not isinstance(obj, dict):
            raise BenchmarkError("expected_object", line_number)
        rows.append(obj)
    return rows


def _identifier(value: Any) -> bool:
    return isinstance(value, str) and bool(ID.fullmatch(value))


def _bounded_text(value: Any, max_len: int) -> bool:
    return isinstance(value, str) and 0 < len(value) <= max_len


def _list_strings(values, limit=32):
    return (isinstance(values, list) and len(values) <= limit and
            all(_identifier(x) for x in values) and len(values) == len(set(values)))


def _index(rows, kind: str) -> dict:
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise BenchmarkError(f"invalid_{kind}_rows")
    result = {}
    for ordinal, row in enumerate(rows, 1):
        if not isinstance(row, dict) or not _identifier(row.get("case_id")):
            raise BenchmarkError(f"invalid_{kind}_case_id", ordinal)
        key = row["case_id"]
        if key in result:
            raise BenchmarkError(f"duplicate_{kind}_case_id", ordinal)
        result[key] = row
    return result


def _case_validate(row, ordinal):
    if set(row) != CASE_KEYS:
        raise BenchmarkError("invalid_case_fields", ordinal)
    if not _identifier(row["scenario_id"]) or not _bounded_text(row["question"], 1000):
        raise BenchmarkError("invalid_case_content", ordinal)
    if not isinstance(row["family"], str) or row["family"] not in FAMILIES:
        raise BenchmarkError("invalid_family", ordinal)
    if row["split"] not in ("dev", "heldout"):
        raise BenchmarkError("invalid_split", ordinal)
    if not _list_strings(row["choices"]) or len(row["choices"]) < 2:
        raise BenchmarkError("invalid_choices", ordinal)
    records = row["records"]
    if not isinstance(records, list) or not (1 <= len(records) <= 32):
        raise BenchmarkError("invalid_records", ordinal)
    record_ids = set()
    for record in records:
        if (not isinstance(record, dict) or set(record) != RECORD_KEYS or
                not _identifier(record["id"]) or record["id"] in record_ids or
                not _bounded_text(record["source_type"], 96) or not _bounded_text(record["text"], 3000)):
            raise BenchmarkError("invalid_record_fields", ordinal)
        record_ids.add(record["id"])
    if row["family"] in ("source_attribution", "timeline") and set(row["choices"]) != record_ids:
        raise BenchmarkError("record_choices_do_not_match", ordinal)
    category_choices = {
        "observation": {"observed","claimed_only","not_supported"},
        "abstention": {"yes","no","unknown"},
        "conflict": {"consistent","conflict","insufficient"},
    }
    if row["family"] in category_choices and set(row["choices"]) != category_choices[row["family"]]:
        raise BenchmarkError("invalid_family_choices", ordinal)


def _response_valid(row, case):
    return (set(row) == RESPONSE_KEYS and _identifier(row.get("answer"))
            and row["answer"] in case["choices"] and _list_strings(row.get("evidence_ids"))
            and set(row["evidence_ids"]).issubset({r["id"] for r in case["records"]}))


def validate(cases, gold):
    """Reject missing, duplicate, mixed-split or inconsistent benchmark inputs."""
    c = _index(cases, "case")
    g = _index(gold, "gold")
    if not c:
        raise BenchmarkError("empty_cases")
    if set(c) != set(g):
        raise BenchmarkError("gold_case_ids_do_not_match")
    seen_scenarios = set()
    splits = set()
    for ordinal, row in enumerate(c.values(), 1):
        _case_validate(row, ordinal)
        scenario = row["scenario_id"]
        if scenario in seen_scenarios:
            raise BenchmarkError("duplicate_scenario", ordinal)
        seen_scenarios.add(scenario)
        splits.add(row["split"])
        label = g[row["case_id"]]
        if not _response_valid(label, row):
            raise BenchmarkError("invalid_gold_label", ordinal)
        # In this release, definite abstention and not-supported labels must
        # have empty evidence sets, while fully supported answers cite evidence.
        no_evidence = (row["family"] == "abstention" and label["answer"] == "unknown") or (
            row["family"] == "observation" and label["answer"] == "not_supported")
        if bool(label["evidence_ids"]) == no_evidence:
            raise BenchmarkError("invalid_gold_evidence_convention", ordinal)
    if len(splits) != 1:
        raise BenchmarkError("mixed_case_splits")
    return c, g


def _ratio(n, d):
    return round(n / d, 6) if d else None


def _metrics(rows):
    total = len(rows)
    valid = sum(r["valid"] for r in rows)
    answer = sum(r["answer_correct"] for r in rows)
    exact = sum(r["evidence_exact"] for r in rows)
    joint = sum(r["joint_correct"] for r in rows)
    unknown = [r for r in rows if r["gold_unknown"]]
    return {
        "cases": total,
        "valid_predictions": valid,
        "missing_predictions": sum(r["state"] == "missing" for r in rows),
        "invalid_predictions": sum(r["state"] == "invalid" for r in rows),
        "answer_correct": answer,
        "evidence_exact_correct": exact,
        "joint_correct": joint,
        "answer_accuracy": _ratio(answer,total),
        "evidence_set_accuracy": _ratio(exact,total),
        "joint_accuracy": _ratio(joint,total),
        "mean_evidence_f1": _ratio(sum(r["evidence_f1"] for r in rows),total),
        "abstention_gold_count": len(unknown),
        "abstention_answer_recall": _ratio(sum(r["answer_correct"] for r in unknown),len(unknown)),
        "false_definite_answer_rate_on_unknown": _ratio(sum(r["valid"] and not r["answer_correct"] for r in unknown),len(unknown)),
    }


def score(cases, gold, predictions):
    """Evaluate structured answers and exact citations; missing/invalid earn zero."""
    c,g = validate(cases,gold)
    p = _index(predictions,"prediction")
    if not set(p).issubset(c):
        raise BenchmarkError("prediction_has_unknown_case_id")
    rows = []
    groups = defaultdict(list)
    for case_id, case in sorted(c.items()):
        target = g[case_id]
        observed = p.get(case_id)
        valid = observed is not None and _response_valid(observed,case)
        state = "valid" if valid else ("missing" if observed is None else "invalid")
        answer_correct = bool(valid and observed["answer"] == target["answer"])
        exact, f1 = False, 0.0
        if valid:
            expected, given = set(target["evidence_ids"]), set(observed["evidence_ids"])
            exact = expected == given
            f1 = 1.0 if not expected and not given else (2*len(expected & given)/(len(expected)+len(given)))
        row = {
            "case_id":case_id,"family":case["family"],"state":state,"valid":bool(valid),
            "answer_correct":answer_correct,"evidence_exact":exact,"joint_correct":answer_correct and exact,
            "evidence_f1":round(f1,6),
            "gold_unknown":case["family"]=="abstention" and target["answer"]=="unknown",
        }
        rows.append(row)
        groups[row["family"]].append(row)
    return {
        "report_schema":1,
        "split":next(iter(c.values()))["split"],
        "metrics":_metrics(rows),
        "families":{name:_metrics(group) for name,group in sorted(groups.items())},
        "cases":rows,
    }


def first_choice(cases):
    """A deliberately trivial offline baseline: first offered choice, no citations."""
    indexed = _index(cases,"case")
    if not indexed:
        raise BenchmarkError("empty_cases")
    for ordinal,row in enumerate(indexed.values(),1):
        _case_validate(row, ordinal)
    return [{"case_id":row["case_id"],"answer":row["choices"][0],"evidence_ids":[]} for row in indexed.values()]
