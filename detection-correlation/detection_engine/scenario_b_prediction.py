"""Exact opportunity matching for one replay-verified Scenario B Run."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .evaluation_report import SCENARIO_B_TARGETS, build_report
from .host import ServiceIdentity
from .outbound import ReviewedOutboundEndpoint
from .recon_web import correlate_recon_web
from .web_host import correlate_web_host
from .host_outbound import correlate_host_outbound
from .scenario_b_replay import verify_reviewed_report
from .scenario_b_runner import _strict_json

ORDERED = frozenset(("CORR-RECON-WEB", "CORR-WEB-HOST", "CORR-HOST-OUTBOUND"))
MINIMUM = {"DET-001": 4, "DET-002": 1, "DET-003": 1, "DET-004": 1,
           "CORR-RECON-WEB": 5, "CORR-WEB-HOST": 2, "CORR-HOST-OUTBOUND": 2,
           "SCENARIO-B-COMPLETE": 7}


def _key(target, refs, known, *, excluded=False):
    if (not isinstance(refs, list)
            or any(not isinstance(ref, str) or ref not in known for ref in refs)
            or len(set(refs)) != len(refs)):
        raise ValueError("invalid opportunity references")
    if excluded and not refs:
        return None
    if len(refs) < MINIMUM[target] or (target in (
            "DET-002", "DET-003", "DET-004", "CORR-WEB-HOST", "CORR-HOST-OUTBOUND"
            ) and len(refs) != MINIMUM[target]):
        raise ValueError("invalid opportunity size")
    def shape(ref):
        event = known[ref]
        return event["source_type"], event["event_category"], event["event_action"]

    flow = ("suricata", "network", "flow")
    web = ("suricata", "web", "http_request")
    nginx = ("nginx", "web", "http_request")
    host = ("auditd", "host", "process_exec")
    shapes = [shape(ref) for ref in refs]
    valid = {
        "DET-001": all(value == flow for value in shapes),
        "DET-002": shapes[0] in (web, nginx),
        "DET-003": shapes[0] == host,
        "DET-004": shapes[0] == flow,
        "CORR-RECON-WEB": shapes[-1] == web and all(v == flow for v in shapes[:-1]),
        "CORR-WEB-HOST": shapes == [web, host],
        "CORR-HOST-OUTBOUND": shapes == [host, flow],
        "SCENARIO-B-COMPLETE": (shapes.count(flow) >= 5 and shapes.count(host) == 1
                                and shapes.count(web) == 1 and shapes.count(nginx) <= 1
                                and all(v in (flow, web, nginx, host) for v in shapes)),
    }[target]
    if not valid:
        raise ValueError("opportunity outside supported event shape")
    return tuple(refs if target in ORDERED else sorted(refs))


def _predictions(events, review, report):
    common = dict(events=events, detections=report["detections"],
                  verified_run=review["verified_run"])
    identity = ServiceIdentity(**review["identity"])
    endpoint = ReviewedOutboundEndpoint(**review["endpoint"])
    results = {target: [] for target in SCENARIO_B_TARGETS}
    for finding in report["detections"]:
        results[finding["rule_id"]].append(finding["event_ids"])
    results["CORR-RECON-WEB"] = [item["event_ids"] for item in
                                correlate_recon_web(**common)]
    results["CORR-WEB-HOST"] = [item["event_ids"] for item in
                               correlate_web_host(**common, identity=identity,
                                                  reviewed_links=review["web_host_links"])]
    results["CORR-HOST-OUTBOUND"] = [item["event_ids"] for item in
                                   correlate_host_outbound(**common, identity=identity,
                                       endpoint=endpoint, reviewed_links=review["host_outbound_links"])]
    if report["canonical_preview"] is not None:
        results["SCENARIO-B-COMPLETE"] = [report["canonical_preview"]["incident"]["event_ids"]]
    return results


def evaluate_reviewed_opportunities(events, review, report, receipt, labels):
    """Match exact pre-defined opportunities; never create actual labels.

    Missing coverage is reported and metrics withheld for that target.
    Review authenticity, observability and negative-opportunity completeness
    remain external responsibilities. This is not a request-level deduplicator.
    """
    if not isinstance(receipt, dict):
        raise ValueError("previously preserved receipt required")
    verified = verify_reviewed_report(events, review, report, expected_receipt=receipt)
    return _evaluate_verified_opportunities(events, review, report, verified, labels)


def _evaluate_verified_opportunities(events, review, report, verified, labels):
    """Internal only: use a same-call verified result, not an external receipt.

    Standalone evaluation must still enter through the replaying public API.
    All label checks and prediction matching remain in this function.
    """
    if (not isinstance(labels, dict) or set(labels) != {
            "schema_version", "dataset_kind", "run_id", "events_sha256", "cases"}
            or labels["schema_version"] != "1.0"
            or labels["run_id"] != review["verified_run"]["run_id"]
            or labels["events_sha256"] != verified["events_sha256"]
            or not isinstance(labels["cases"], list) or not labels["cases"]):
        raise ValueError("invalid or mismatched opportunity dataset")
    known = {event["event_id"]: event for event in events}
    emitted = {}
    for target, rows in _predictions(events, review, report).items():
        keys = [_key(target, refs, known) for refs in rows]
        if len(keys) != len(set(keys)):
            raise ValueError("ambiguous prediction opportunity")
        emitted[target] = set(keys)
    seen = {target: set() for target in SCENARIO_B_TARGETS}
    excluded_matches = dict.fromkeys(SCENARIO_B_TARGETS, 0)
    cases = []
    common = {"target", "case_id", "status", "event_ids", "reviewer"}
    for row in labels["cases"]:
        if not isinstance(row, dict) or not common <= set(row):
            raise ValueError("invalid opportunity row")
        target, status = row["target"], row["status"]
        if not isinstance(target, str) or target not in emitted:
            raise ValueError("unknown target")
        if not isinstance(row["reviewer"], str) or not row["reviewer"].strip():
            raise ValueError("reviewer required")
        if status not in ("evaluated", "excluded"):
            raise ValueError("invalid opportunity status")
        key = _key(target, row["event_ids"], known, excluded=status == "excluded")
        if key is not None:
            if key in seen[target]:
                raise ValueError("duplicate opportunity")
            seen[target].add(key)
        case = {field: row[field] for field in ("target", "case_id", "status")}
        if status == "evaluated":
            if (set(row) != common | {"actual_positive", "ground_truth_basis"}
                    or not isinstance(row["ground_truth_basis"], str)
                    or not row["ground_truth_basis"].strip()):
                raise ValueError("independent ground truth required")
            case.update(actual_positive=row["actual_positive"],
                        predicted_positive=key in emitted[target])
        else:
            if set(row) != common | {"reason"}:
                raise ValueError("invalid excluded row")
            case["reason"] = row["reason"]
            excluded_matches[target] += int(key in emitted[target])
        cases.append(case)
    evaluation = build_report({"schema_version": "1.1",
                               "dataset_kind": labels["dataset_kind"], "cases": cases})
    coverage = {}
    for target in SCENARIO_B_TARGETS:
        unmatched = len(emitted[target] - seen[target])
        coverage[target] = {"emitted": len(emitted[target]), "unmatched": unmatched,
                            "matched_excluded": excluded_matches[target],
                            "all_emitted_accounted_for": unmatched == 0}
        if unmatched:
            evaluation["targets"][target]["metrics"] = None
    return {"schema_version": "1.0", "evaluation": evaluation,
            "prediction_coverage": coverage, "replay_verified": True,
            "ground_truth_authenticated": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Evaluate explicit opportunities against replay-verified output")
    parser.add_argument("--events", type=Path, action="append", required=True)
    for name in ("review", "report", "receipt", "labels"):
        parser.add_argument("--" + name, type=Path, required=True)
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
        values = [_strict_json(getattr(args, name).read_text(encoding="utf-8"))
                  for name in ("review", "report", "receipt", "labels")]
        result = evaluate_reviewed_opportunities(events, *values)
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        print("Opportunity evaluation failed: unreadable, invalid or inconsistent input.",
              file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
