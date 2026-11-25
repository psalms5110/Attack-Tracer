"""Offline reviewed Scenario B runner. No database or network writes."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import tempfile

from jsonschema import Draft202012Validator

from .host import ServiceIdentity, detect_det003
from .outbound import ReviewedOutboundEndpoint, detect_det004
from .recon import detect_det001
from .rules import detect_det002
from .recon_web import _index, _traceable, _utc, _validate_manifest
from .scenario_b import reconstruct_scenario_b
from .scenario_b_storage import prepare_scenario_b_storage, verify_scenario_b_storage

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = {"verified_run", "identity", "endpoint", "web_host_links", "host_outbound_links"}


def _strict_json(text):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    def reject_constant(_):
        raise ValueError("non-finite JSON constant")

    result = json.loads(text, object_pairs_hook=unique, parse_constant=reject_constant)
    json.dumps(result, allow_nan=False)  # also reject overflowed floating numbers
    return result


def _validator(name):
    schema = _strict_json((ROOT / "docs/specs/schemas" / (name + ".schema.json")).read_text(
        encoding="utf-8"))
    return Draft202012Validator(schema)


def _validate(validator, item):
    if not validator.is_valid(item):
        raise ValueError("record does not match repository schema")


def analyze_reviewed_run(events, review, *, detected_at=None):
    """Generate supported detections and optional complete storage preview.

    Require exact Run membership and independent review inputs. No automatic
    review assertions, arbitrary selection, partial promotion or persistence.
    """
    if (not isinstance(review, dict) or not REQUIRED <= review.keys()
            or not review.keys() <= REQUIRED | {"http_candidate"}):
        raise ValueError("invalid review fields")
    for name in ("web_host_links", "host_outbound_links"):
        if not isinstance(review[name], list):
            raise ValueError("reviewed links must be lists")
    if not isinstance(review["identity"], dict) or not isinstance(review["endpoint"], dict):
        raise ValueError("reviewed configuration must be objects")
    if review.get("http_candidate") is not None and not isinstance(review["http_candidate"], dict):
        raise ValueError("HTTP candidate must be an object")
    json.dumps(review, allow_nan=False)
    identity = ServiceIdentity(**review["identity"])
    endpoint = ReviewedOutboundEndpoint(**review["endpoint"])
    attested = _validate_manifest(review["verified_run"])
    if attested is None:
        raise ValueError("reviewed Run required")
    _, approved = attested
    if not isinstance(events, list):
        raise ValueError("Events must be a list")
    index = _index(events, "event_id")
    if set(index) != approved:
        raise ValueError("input Event membership differs from reviewed Run")
    validator = _validator("common-event")
    scoped = [index[eid] for eid in sorted(index)]
    for event in scoped:
        json.dumps(event, allow_nan=False)
        _validate(validator, event)
        if not _traceable(event):
            raise ValueError("missing evidence reference")
        _utc(event["timestamp"])
    when = datetime.now(timezone.utc) if detected_at is None else detected_at
    if not isinstance(when, datetime) or when.utcoffset() != timezone.utc.utcoffset(when):
        raise ValueError("detected_at must be an aware UTC datetime")

    findings = detect_det001(scoped, detected_at=when)
    for event in scoped:
        for result in (detect_det002(event, detected_at=when),
                       detect_det003(event, identity=identity, detected_at=when),
                       detect_det004(event, endpoint=endpoint, detected_at=when)):
            if result is not None:
                findings.append(result)
    _index(findings, "detection_id")
    findings.sort(key=lambda item: item["detection_id"])
    det_validator = _validator("detection-result")
    for finding in findings:
        _validate(det_validator, finding)

    inputs = dict(events=scoped, detections=findings, identity=identity, endpoint=endpoint,
                  verified_run=review["verified_run"], web_host_links=review["web_host_links"],
                  host_outbound_links=review["host_outbound_links"],
                  http_candidate=review.get("http_candidate"))
    preview = reconstruct_scenario_b(**inputs)
    handoff = None
    if preview is not None:
        handoff = prepare_scenario_b_storage(preview, **inputs)
        verify_scenario_b_storage(handoff, preview=preview, **inputs)
        incident_validator = _validator("incident")
        _validate(incident_validator, preview["incident"])
        _validate(incident_validator, handoff["incident"])
    counts = Counter(item["rule_id"] for item in findings)
    return {
        "schema_version": "0.1.0",
        "status": "candidate_preview" if preview is not None else "no_complete_candidate",
        "detected_at": when.isoformat().replace("+00:00", "Z"),
        "event_count": len(scoped),
        "detection_counts": {rule: counts[rule] for rule in ("DET-001", "DET-002", "DET-003", "DET-004")},
        "detections": findings,
        "canonical_preview": preview,
        "unpersisted_storage_handoff": handoff,
        "external_review_authenticated": False,
        "database_written": False,
    }


def _publish(report, path):
    """Stage one private JSON file and publish without overwrite."""
    with tempfile.TemporaryDirectory(prefix=".scenario-b-", dir=path.parent) as tmp:
        staged = Path(tmp) / "report.json"
        fd = os.open(staged, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(report, stream, ensure_ascii=False, sort_keys=True, allow_nan=False)
            stream.write("\n")
        os.link(staged, path)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline Scenario B preview; no database writes")
    parser.add_argument("--events", type=Path, action="append", required=True,
                        help="Reviewed Common Event JSONL file; repeat for each source")
    parser.add_argument("--review", type=Path, required=True,
                        help="Externally reviewed configuration and Run manifest JSON")
    parser.add_argument("--output", type=Path, required=True,
                        help="New JSON report in an existing restricted directory")
    parser.add_argument("--detected-at", help="Optional UTC creation time for reproducible replay")
    args = parser.parse_args(argv)
    try:
        events = []
        for path in args.events:
            with path.open(encoding="utf-8") as stream:
                for line in stream:
                    if line.strip():
                        item = _strict_json(line)
                        if not isinstance(item, dict):
                            raise ValueError("expected Event object")
                        events.append(item)
        review = _strict_json(args.review.read_text(encoding="utf-8"))
        report = analyze_reviewed_run(events, review,
                                      detected_at=_utc(args.detected_at) if args.detected_at else None)
        _publish(report, args.output)
        print(json.dumps({"status": report["status"], "event_count": report["event_count"],
                          "detection_counts": report["detection_counts"], "database_written": False},
                         sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, OverflowError) as exc:
        print("Scenario B preview failed: " + type(exc).__name__, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
