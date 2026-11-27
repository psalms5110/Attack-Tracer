"""Read explicitly reviewed evaluation CSV; aggregate without exporting private rows."""
from __future__ import annotations

import argparse
import csv
import io
import json
from pathlib import Path
import sys

from .evaluation import valid_case_id
from .evaluation_report import MAX_BYTES, build_report

HEADER = (
    "target", "case_id", "run_id", "opportunity_definition", "ground_truth_basis",
    "reviewer", "actual_positive", "prediction_basis", "predicted_positive",
    "status", "exclusion_reason", "rule_version", "policy_ref",
)
REQUIRED_CONTEXT = (
    "run_id", "opportunity_definition", "reviewer", "rule_version", "policy_ref",
)


def _boolean(value):
    if value == "true":
        return True
    if value == "false":
        return False
    raise ValueError("explicit boolean label required")


def report_from_csv(raw: bytes, *, dataset_kind: str) -> dict:
    """Require explicit case labels and review context, not legacy intent labels.

    Review context is checked for presence, not authenticity; it is never
    forwarded to the aggregate report. Excluded rows must have blank labels.
    """
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError("invalid CSV size or type")
    if dataset_kind not in ("synthetic", "lab_reviewed"):
        raise ValueError("invalid dataset kind")
    text = raw.decode("utf-8-sig")
    if "\x00" in text:
        raise ValueError("invalid CSV content")
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    if next(reader, None) != list(HEADER):
        raise ValueError("unexpected CSV header")
    cases = []
    for values in reader:
        if len(values) != len(HEADER):
            raise ValueError("invalid CSV row width")
        row = dict(zip(HEADER, values))
        if any(not row[key].strip() for key in REQUIRED_CONTEXT):
            raise ValueError("missing review context")
        if not valid_case_id(row["case_id"]):
            raise ValueError("invalid case ID")
        case = {key: row[key] for key in ("target", "case_id", "status")}
        if row["status"] == "evaluated":
            if (row["exclusion_reason"] or not row["ground_truth_basis"].strip()
                    or not row["prediction_basis"].strip()):
                raise ValueError("invalid evaluated row")
            case.update(actual_positive=_boolean(row["actual_positive"]),
                        predicted_positive=_boolean(row["predicted_positive"]))
        elif row["status"] == "excluded":
            if row["actual_positive"] or row["predicted_positive"]:
                raise ValueError("excluded row must not contain labels")
            case["reason"] = row["exclusion_reason"]
        else:
            raise ValueError("invalid review status")
        cases.append(case)
    return build_report({"schema_version": "1.1", "dataset_kind": dataset_kind,
                         "cases": cases})


def main(argv=None):
    parser = argparse.ArgumentParser(description="Aggregate reviewed evaluation CSV (no raw rows in output)")
    parser.add_argument("input", help="private UTF-8 CSV file or - for stdin")
    parser.add_argument("--dataset-kind", required=True, choices=("synthetic", "lab_reviewed"))
    args = parser.parse_args(argv)
    try:
        if args.input == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.input).open("rb") as source:
                raw = source.read(MAX_BYTES + 1)
        report = report_from_csv(raw, dataset_kind=args.dataset_kind)
    except (OSError, ValueError, TypeError, csv.Error, RecursionError):
        print("Evaluation CSV failed: unreadable or invalid dataset.", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
