"""Offline, case-labelled evaluation report. No DB or raw log access."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .evaluation import evaluate_binary_cases

# Preserve the exact v1.0 report contract for existing consumers.
TARGETS = ("DET-001", "DET-002", "CORR-RECON-WEB")
SCENARIO_B_TARGETS = (
    "DET-001", "DET-002", "DET-003", "DET-004",
    "CORR-RECON-WEB", "CORR-WEB-HOST", "CORR-HOST-OUTBOUND",
    "SCENARIO-B-COMPLETE",
)
TARGETS_BY_VERSION = {"1.0": TARGETS, "1.1": SCENARIO_B_TARGETS}
EXCLUSION_REASONS = (
    "ground_truth_unverified", "run_boundary_unknown", "missing_evidence",
    "execution_failed", "out_of_scope",
)
MAX_BYTES = 2 * 1024 * 1024


def build_report(dataset: dict) -> dict:
    """Aggregate explicit labels per target; never infer a negative from missing data.

    dataset_kind is the input author's claim, not independent provenance proof.
    A target with no eligible observations has metrics=None, not a perfect score.
    """
    if not isinstance(dataset, dict) or set(dataset) != {
        "schema_version", "dataset_kind", "cases"
    }:
        raise ValueError("invalid evaluation dataset envelope")
    version = dataset["schema_version"]
    if not isinstance(version, str) or version not in TARGETS_BY_VERSION:
        raise ValueError("invalid evaluation schema version")
    targets = TARGETS_BY_VERSION[version]
    kind = dataset["dataset_kind"]
    if kind not in ("synthetic", "lab_reviewed"):
        raise ValueError("invalid dataset kind")
    cases = dataset["cases"]
    if not isinstance(cases, list) or not cases:
        raise ValueError("evaluation dataset requires cases")
    grouped = {target: [] for target in targets}
    exclusions = {target: {reason: 0 for reason in EXCLUSION_REASONS} for target in targets}
    seen = set()
    common = {"target", "case_id", "status"}
    for row in cases:
        if not isinstance(row, dict) or not common <= set(row):
            raise ValueError("invalid evaluation row")
        target, case_id, status = row["target"], row["case_id"], row["status"]
        if not isinstance(target, str) or target not in targets:
            raise ValueError("invalid evaluation target")
        if not isinstance(case_id, str) or not case_id.strip() or (target, case_id) in seen:
            raise ValueError("missing or duplicate target/case ID")
        seen.add((target, case_id))
        if status == "evaluated":
            if set(row) != common | {"actual_positive", "predicted_positive"}:
                raise ValueError("invalid evaluated row fields")
            if type(row["actual_positive"]) is not bool or type(row["predicted_positive"]) is not bool:
                raise ValueError("evaluation labels must be boolean")
            grouped[target].append({
                "case_id": case_id,
                "actual_positive": row["actual_positive"],
                "predicted_positive": row["predicted_positive"],
            })
        elif status == "excluded":
            if set(row) != common | {"reason"} or not isinstance(row["reason"], str) or row["reason"] not in EXCLUSION_REASONS:
                raise ValueError("invalid excluded row")
            exclusions[target][row["reason"]] += 1
        else:
            raise ValueError("invalid evaluation status")

    results = {}
    for target in targets:
        eligible = len(grouped[target])
        excluded = sum(exclusions[target].values())
        results[target] = {
            "total_cases": eligible + excluded,
            "evaluated_cases": eligible,
            "excluded_cases": excluded,
            "exclusion_reasons": exclusions[target],
            "metrics": evaluate_binary_cases(grouped[target]) if eligible else None,
        }
    return {
        "schema_version": version,
        "dataset_kind": kind,
        "provenance_verified_by_tool": False,
        "total_cases": len(cases),
        "evaluated_cases": sum(len(group) for group in grouped.values()),
        "excluded_cases": sum(sum(group.values()) for group in exclusions.values()),
        "targets": results,
    }


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON field")
        obj[key] = value
    return obj


def _reject_constant(value):
    raise ValueError("non-standard JSON constant")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Aggregate independently labelled evaluation cases.")
    parser.add_argument("input", help="private UTF-8 JSON dataset path, or - for stdin")
    args = parser.parse_args(argv)
    try:
        if args.input == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.input).open("rb") as source:
                raw = source.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("dataset too large")
        dataset = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                             parse_constant=_reject_constant)
        report = build_report(dataset)
    except (OSError, ValueError, TypeError, RecursionError):
        # Do not echo private paths, case IDs, unknown values or source text.
        print("Evaluation failed: unreadable or invalid dataset.", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
