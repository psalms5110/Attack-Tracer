"""Reconstruct an evidence-limited Incident *candidate* from one HTTP pair.

Phase 7 initial slice: one unambiguous DET-002 Nginx/Suricata observation
pair maps to one candidate Incident. This is not multistage attack-path
reconstruction, proof of compromise, or a database writer.
"""
from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

from .correlation import _load_jsonl, correlate_det002
from .handoff import prepare_incident_reason


INCIDENT_VERSION = "0.1.0"


def _index(records: Sequence[Mapping[str, Any]], field: str) -> dict[str, Mapping[str, Any]]:
    """Reject duplicates rather than silently attaching the wrong evidence."""
    if not isinstance(records, (list, tuple)):
        raise ValueError(f"{field} input must be a sequence")
    indexed: dict[str, Mapping[str, Any]] = {}
    for record in records:
        if not isinstance(record, Mapping):
            raise ValueError(f"{field} must contain objects")
        key = record.get(field)
        if not isinstance(key, str) or not key.strip():
            raise ValueError(f"{field} must be a non-empty string")
        if key in indexed:
            raise ValueError(f"duplicate {field}")
        indexed[key] = record
    return indexed


def _timestamp(event: Mapping[str, Any]) -> datetime:
    value = event.get("timestamp")
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("Event timestamp must be UTC ISO 8601 Z")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid Event timestamp") from exc
    if parsed.utcoffset() is None or parsed.utcoffset().total_seconds() != 0:
        raise ValueError("Event timestamp must be UTC")
    return parsed


def reconstruct_http_candidate(
    candidate: Mapping[str, Any],
    *,
    events: Sequence[Mapping[str, Any]],
    detections: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Return a Backend Incident v0.1.0 candidate; never save or confirm it.

    Re-runs the correlation rule over the referenced pair, so a stale or
    tampered candidate cannot silently become an Incident. Other unrelated
    Events and Detections are permitted in the input collections.
    """
    if not isinstance(candidate, Mapping):
        raise ValueError("candidate must be an object")
    event_index = _index(events, "event_id")
    detection_index = _index(detections, "detection_id")
    event_ids = candidate.get("event_ids")
    detection_ids = candidate.get("detection_ids")
    if (not isinstance(event_ids, list) or len(event_ids) != 2
            or any(not isinstance(x, str) or not x.strip() for x in event_ids)
            or len(set(event_ids)) != 2):
        raise ValueError("candidate must reference two unique Events")
    if (not isinstance(detection_ids, list) or len(detection_ids) != 2
            or any(not isinstance(x, str) or not x.strip() for x in detection_ids)
            or len(set(detection_ids)) != 2):
        raise ValueError("candidate must reference two unique Detections")
    try:
        selected_events = [event_index[x] for x in event_ids]
        selected_detections = [detection_index[x] for x in detection_ids]
    except KeyError as exc:
        raise ValueError("candidate references a missing Event or Detection") from exc
    if any(event.get("schema_version") != INCIDENT_VERSION for event in selected_events):
        raise ValueError("unsupported Event schema_version")
    if any(det.get("schema_version") != INCIDENT_VERSION for det in selected_detections):
        raise ValueError("unsupported Detection schema_version")

    by_source = {item.get("source_type"): item for item in selected_events}
    if set(by_source) != {"nginx", "suricata"}:
        raise ValueError("candidate requires one Nginx and one Suricata Event")
    by_event = {}
    for det in selected_detections:
        refs = det.get("event_ids")
        if not isinstance(refs, list) or len(refs) != 1 or refs[0] not in event_ids:
            raise ValueError("Detection must reference one candidate Event")
        if refs[0] in by_event:
            raise ValueError("multiple Detections reference one candidate Event")
        by_event[refs[0]] = det
    if set(by_event) != set(event_ids):
        raise ValueError("each candidate Event requires a Detection")

    criteria = candidate.get("matching_criteria")
    if not isinstance(criteria, Mapping):
        raise ValueError("candidate matching_criteria missing")
    validated = correlate_det002(
        [by_source["nginx"]], [by_source["suricata"]],
        [by_event[by_source["nginx"]["event_id"]]],
        [by_event[by_source["suricata"]["event_id"]]],
        window_seconds=criteria.get("window_seconds"),
    )
    if len(validated) != 1 or dict(candidate) != validated[0]:
        raise ValueError("candidate does not match validated observation pair")

    # A selected pair may be valid alone but no longer 1:1 after additional
    # observations arrive. Recheck the *entire supplied* HTTP evidence set.
    # This does not attest that all observations belong to one verified Run.
    source_events = {"nginx": [], "suricata": []}
    source_detections = {"nginx": [], "suricata": []}
    for event in event_index.values():
        source = event.get("source_type")
        if source in source_events:
            source_events[source].append(event)
    for detection in detection_index.values():
        if detection.get("rule_id") != "DET-002":
            continue
        refs = detection.get("event_ids")
        if (not isinstance(refs, list) or len(refs) != 1
                or not isinstance(refs[0], str)):
            raise ValueError("invalid DET-002 Event reference")
        referenced_event = event_index.get(refs[0])
        if referenced_event is None:
            raise ValueError("DET-002 references a missing Event")
        source = referenced_event.get("source_type")
        if source not in source_detections:
            raise ValueError("DET-002 references an unsupported source")
        source_detections[source].append(detection)
    all_matches = correlate_det002(
        source_events["nginx"], source_events["suricata"],
        source_detections["nginx"], source_detections["suricata"],
        window_seconds=criteria["window_seconds"],
    )
    if dict(candidate) not in all_matches:
        raise ValueError("HTTP candidate is ambiguous or stale in supplied evidence")

    ordered = sorted(selected_events, key=lambda event: (_timestamp(event), event["event_id"]))
    incident_event_ids = [item["event_id"] for item in ordered]
    incident_detection_ids = sorted(detection_ids)
    reason = prepare_incident_reason(
        candidate,
        incident_event_ids=incident_event_ids,
        incident_detection_ids=incident_detection_ids,
    )
    digest = hashlib.sha256(json.dumps(
        [INCIDENT_VERSION, "candidate_same_http_request", reason["reason_id"]],
        separators=(",", ":"),
    ).encode("utf-8")).hexdigest()
    return {
        "schema_version": INCIDENT_VERSION,
        "incident_id": "inc_" + digest,
        "title": "Review candidate: cross-source HTTP observation",
        "status": "candidate",
        "start_time": ordered[0]["timestamp"],
        "end_time": ordered[-1]["timestamp"],
        "severity": None,
        "confidence": None,
        "event_ids": incident_event_ids,
        "detection_ids": incident_detection_ids,
        "correlation_reasons": [reason],
    }


def reconstruct_http_candidates(
    candidates: Sequence[Mapping[str, Any]],
    *,
    events: Sequence[Mapping[str, Any]],
    detections: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Convert separate unambiguous observation pairs; never join stages."""
    if not isinstance(candidates, (list, tuple)):
        raise ValueError("candidates input must be a sequence")
    output = []
    used_event_ids: set[str] = set()
    for candidate in candidates:
        incident = reconstruct_http_candidate(candidate, events=events, detections=detections)
        if used_event_ids.intersection(incident["event_ids"]):
            raise ValueError("candidate Events overlap across Incidents")
        used_event_ids.update(incident["event_ids"])
        output.append(incident)
    output.sort(key=lambda item: (item["start_time"], item["incident_id"]))
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build candidate Incidents from validated DET-002 observation pairs")
    for name in ("events-nginx", "events-suricata", "detections-nginx", "detections-suricata", "candidates"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        results = reconstruct_http_candidates(
            _load_jsonl(args.candidates),
            events=_load_jsonl(args.events_nginx) + _load_jsonl(args.events_suricata),
            detections=_load_jsonl(args.detections_nginx) + _load_jsonl(args.detections_suricata),
        )
        for item in results:
            print(json.dumps(item, ensure_ascii=False))
        return 0
    except (OSError, ValueError, TypeError) as exc:
        # Report the failure category, never log raw paths or Event contents.
        print(f"Incident reconstruction failed: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
