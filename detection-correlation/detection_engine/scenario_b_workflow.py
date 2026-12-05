"""Orchestrate a single reviewed Scenario B Run into a private offline package."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .scenario_b_runner import analyze_reviewed_run, _strict_json, _publish
from .scenario_b_replay import verify_reviewed_report
from .scenario_b_diagnostics import _diagnose_verified_run
from .scenario_b_prediction import _evaluate_verified_opportunities
from .recon_web import _utc

PACKAGE_FIELDS = {
    "schema_version", "receipt_scope", "report", "receipt", "diagnostics",
    "evaluation", "evaluation_status", "database_written",
}


def build_run_package(events, review, *, detected_at=None, previous=None, labels=None):
    """Create or replay a private package; evaluate only against a preserved baseline.

    First execution binds the current inputs, not historical authenticity.
    Previous package trust/preservation and independent labels are external
    responsibilities. Its diagnostic/evaluation sections are not reused.
    """
    if labels is not None and previous is None:
        raise ValueError("evaluation requires a previously preserved package")
    if previous is None:
        report = analyze_reviewed_run(events, review, detected_at=detected_at)
        receipt = verify_reviewed_report(events, review, report)
        scope = "current_execution"
    else:
        if detected_at is not None:
            raise ValueError("replay uses the preserved detection timestamp")
        if (not isinstance(previous, dict) or set(previous) != PACKAGE_FIELDS
                or previous["schema_version"] != "1.0"
                or previous["database_written"] is not False
                or not isinstance(previous["report"], dict)
                or not isinstance(previous["receipt"], dict)):
            raise ValueError("invalid previous package")
        report = previous["report"]
        receipt = verify_reviewed_report(events, review, report,
                                         expected_receipt=previous["receipt"])
        scope = "provided_baseline_matched"
    # The exact report and input snapshots were just replay-verified above.
    # Reuse that result within this synchronous call only. Never accept an
    # externally supplied "verified" flag, cache, or skip-verification option.
    diagnostics = _diagnose_verified_run(events, review, report, receipt)
    evaluation = None
    if labels is not None:
        evaluation = _evaluate_verified_opportunities(events, review, report, receipt, labels)
    return {
        "schema_version": "1.0",
        "receipt_scope": scope,
        "report": report,
        "receipt": receipt,
        "diagnostics": diagnostics,
        "evaluation": evaluation,
        "evaluation_status": "evaluated" if evaluation is not None else "not_requested",
        "database_written": False,
    }


def _read_object(path):
    value = _strict_json(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("expected JSON object")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description="Private offline Scenario B workflow")
    parser.add_argument("--events", type=Path, action="append", required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True,
                        help="New private package file in an existing restricted directory")
    parser.add_argument("--detected-at", help="Optional UTC timestamp for initial execution")
    parser.add_argument("--previous", type=Path, help="Previously preserved package to replay")
    parser.add_argument("--labels", type=Path, help="Independent opportunity labels; requires --previous")
    args = parser.parse_args(argv)
    try:
        if args.labels is not None and args.previous is None:
            raise ValueError("labels require a preserved baseline")
        if args.previous is not None and args.detected_at is not None:
            raise ValueError("replay timestamp cannot be overridden")
        events = []
        for path in args.events:
            with path.open(encoding="utf-8") as stream:
                for line in stream:
                    if line.strip():
                        value = _strict_json(line)
                        if not isinstance(value, dict):
                            raise ValueError("expected Event object")
                        events.append(value)
        result = build_run_package(
            events, _read_object(args.review),
            detected_at=_utc(args.detected_at) if args.detected_at is not None else None,
            previous=_read_object(args.previous) if args.previous is not None else None,
            labels=_read_object(args.labels) if args.labels is not None else None,
        )
        summary = json.dumps({
            "status": result["report"]["status"],
            "receipt_scope": result["receipt_scope"],
            "evaluation_status": result["evaluation_status"],
            "event_count": result["report"]["event_count"],
            "detection_counts": result["report"]["detection_counts"],
            "blockers": result["diagnostics"]["blockers"],
            "database_written": False,
        }, sort_keys=True, allow_nan=False)
        _publish(result, args.output)
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        print("Scenario B workflow failed: unreadable, invalid, inconsistent or existing output.",
              file=sys.stderr)
        return 2
    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
