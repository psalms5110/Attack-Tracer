"""Aggregate independent, replay-verified Scenario B evaluations."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .evaluation import metrics_from_counts
from .evaluation_report import SCENARIO_B_TARGETS, EXCLUSION_REASONS
from .scenario_b_prediction import evaluate_reviewed_opportunities
from .scenario_b_runner import _strict_json
from .scenario_b_replay import _canonical

COUNT_KEYS = ("true_positive", "false_positive", "true_negative", "false_negative")
FIELDS = {"events", "review", "report", "receipt", "labels"}
MAX_RUNS = 100


def evaluate_multiple_runs(runs):
    """Replay each Run independently; aggregate counts, never average ratios.

    Reject repeated Run IDs, Event IDs and raw references conservatively.
    Distinct identifiers cannot prove independent real-world observations.
    """
    if not isinstance(runs, list) or not 2 <= len(runs) <= MAX_RUNS:
        raise ValueError("expected two to one hundred independent Runs")
    run_ids, event_ids, raw_refs, snapshots = set(), set(), set(), set()
    per_run = []
    kind = None
    for run in runs:
        if not isinstance(run, dict) or set(run) != FIELDS:
            raise ValueError("invalid Run envelope")
        result = evaluate_reviewed_opportunities(**run)
        current_kind = result["evaluation"]["dataset_kind"]
        if kind is not None and kind != current_kind:
            raise ValueError("mixed dataset kinds")
        kind = current_kind
        rid = run["review"]["verified_run"]["run_id"]
        ids = {event["event_id"] for event in run["events"]}
        refs = {_canonical(event["raw_ref"]) for event in run["events"]}
        snapshot = run["receipt"]["events_sha256"]
        if rid in run_ids or ids & event_ids or refs & raw_refs or snapshot in snapshots:
            raise ValueError("overlapping Run identity or evidence")
        run_ids.add(rid)
        event_ids.update(ids)
        raw_refs.update(refs)
        snapshots.add(snapshot)
        per_run.append(result)

    targets = {}
    for target in SCENARIO_B_TARGETS:
        rows = [result["evaluation"]["targets"][target] for result in per_run]
        coverage = [result["prediction_coverage"][target] for result in per_run]
        excluded = sum(row["excluded_cases"] for row in rows)
        evaluated = sum(row["evaluated_cases"] for row in rows)
        unmatched = sum(row["unmatched"] for row in coverage)
        # If any Run withholds metrics, don't silently drop its cases.
        blocked = sum(not row["all_emitted_accounted_for"] for row in coverage)
        metrics = None
        if evaluated and not blocked:
            counts = [sum(row["metrics"][key] for row in rows if row["metrics"] is not None)
                      for key in COUNT_KEYS]
            if sum(counts) != evaluated:
                raise ValueError("inconsistent confusion matrix")
            metrics = metrics_from_counts(*counts)
        targets[target] = {
            "total_cases": evaluated + excluded,
            "evaluated_cases": evaluated,
            "excluded_cases": excluded,
            "exclusion_reasons": {reason: sum(row["exclusion_reasons"][reason] for row in rows)
                                  for reason in EXCLUSION_REASONS},
            "emitted": sum(row["emitted"] for row in coverage),
            "unmatched": unmatched,
            "matched_excluded": sum(row["matched_excluded"] for row in coverage),
            "coverage_blocked_runs": blocked,
            "metrics": metrics,
        }
    return {
        "schema_version": "1.0",
        "dataset_kind": kind,
        "run_count": len(per_run),
        "replay_verified": True,
        "ground_truth_authenticated": False,
        "independence_authenticated": False,
        "targets": targets,
        "per_run": [{"run_index": index, **result} for index, result in enumerate(per_run, 1)],
    }


def _load_bundle(path):
    """Read private bundle containing file paths relative to its directory."""
    manifest = _strict_json(path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or set(manifest) != FIELDS:
        raise ValueError("invalid file bundle")
    paths = manifest["events"]
    if not isinstance(paths, list) or not paths:
        raise ValueError("Event files required")
    events = []
    for name in paths:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("invalid Event file")
        with (path.parent / name).open(encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    value = _strict_json(line)
                    if not isinstance(value, dict):
                        raise ValueError("expected Event object")
                    events.append(value)
    result = {"events": events}
    for key in sorted(FIELDS - {"events"}):
        name = manifest[key]
        if not isinstance(name, str) or not name.strip():
            raise ValueError("invalid bundle file")
        result[key] = _strict_json((path.parent / name).read_text(encoding="utf-8"))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="Aggregate independently reviewed Run bundles")
    parser.add_argument("--run", type=Path, action="append", required=True)
    args = parser.parse_args(argv)
    try:
        if not 2 <= len(args.run) <= MAX_RUNS:
            raise ValueError("invalid Run count")
        result = evaluate_multiple_runs([_load_bundle(path) for path in args.run])
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        print("Multi-Run evaluation failed: unreadable, invalid or overlapping input.",
              file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
