"""Offline replay check and private reproducibility receipt for reviewed Scenario B."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from .recon_web import _utc
from .scenario_b_runner import _strict_json, analyze_reviewed_run


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def verify_reviewed_report(events, review, report, *, expected_receipt=None):
    """Replay exact output and bind all current input snapshots in a private receipt.

    Not authentication of review, original log integrity, completeness or historical
    execution. Compare to a separately preserved trusted receipt to detect changes
    in inputs that do not affect analysis output.
    """
    if not isinstance(report, dict) or not isinstance(report.get("detected_at"), str):
        raise ValueError("invalid offline preview")
    regenerated = analyze_reviewed_run(events, review, detected_at=_utc(report["detected_at"]))
    if _canonical(report) != _canonical(regenerated):
        raise ValueError("offline preview differs from replay")
    ordered_events = sorted(events, key=lambda event: event["event_id"])
    sources = Counter(event["source_type"] for event in ordered_events)
    bundle = regenerated["unpersisted_storage_handoff"]
    candidate = None
    if bundle is not None:
        incident, graph = bundle["incident"], bundle["attack_path"]
        kinds = Counter(edge["evidence_kind"] for edge in graph["edges"])
        candidate = {
            "event_count": len(incident["event_ids"]),
            "detection_count": len(incident["detection_ids"]),
            "reason_count": len(incident["correlation_reasons"]),
            "node_count": len(graph["nodes"]),
            "edge_count": len(graph["edges"]),
            "observed_edge_count": kinds["observed"],
            "inferred_edge_count": kinds["inferred"],
        }
    receipt = {
        "schema_version": "1.0",
        "status": regenerated["status"],
        "detected_at": regenerated["detected_at"],
        "event_count": regenerated["event_count"],
        "source_counts": {source: sources[source] for source in ("nginx", "suricata", "auditd")},
        "detection_counts": regenerated["detection_counts"],
        "candidate": candidate,
        "events_sha256": _digest(ordered_events),
        "review_sha256": _digest(review),
        "report_sha256": _digest(regenerated),
        "replay_verified": True,
        "external_review_authenticated": False,
        "database_written": False,
    }
    if expected_receipt is not None and _canonical(expected_receipt) != _canonical(receipt):
        raise ValueError("receipt differs from current replay")
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description="Verify an offline preview and emit a private replay receipt")
    parser.add_argument("--events", type=Path, action="append", required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--expected-receipt", type=Path)
    args = parser.parse_args(argv)
    try:
        events = []
        for path in args.events:
            with path.open(encoding="utf-8") as stream:
                for line in stream:
                    if line.strip():
                        event = _strict_json(line)
                        if not isinstance(event, dict):
                            raise ValueError("expected Event object")
                        events.append(event)
        review = _strict_json(args.review.read_text(encoding="utf-8"))
        report = _strict_json(args.report.read_text(encoding="utf-8"))
        expected = None
        if args.expected_receipt is not None:
            expected = _strict_json(args.expected_receipt.read_text(encoding="utf-8"))
            if not isinstance(expected, dict):
                raise ValueError("expected receipt must be an object")
        receipt = verify_reviewed_report(events, review, report, expected_receipt=expected)
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        print("Scenario B replay failed: unreadable, invalid or inconsistent input.", file=sys.stderr)
        return 2
    print(json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
