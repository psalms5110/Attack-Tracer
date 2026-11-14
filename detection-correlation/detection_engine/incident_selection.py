"""Select non-overlapping Incident candidates before any Backend save.

This is a pure Detection-side review helper. It never mutates input records,
writes to PostgreSQL, or treats inferred relations as confirmed incidents.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


def _record(value: object, label: str) -> tuple[str, set[str], set[str], dict[str, dict[str, Any]]]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} must be an object")
    incident_id = value.get("incident_id")
    if not isinstance(incident_id, str) or not incident_id.strip():
        raise ValueError(f"{label} requires incident_id")
    if value.get("schema_version") != "0.1.0" or value.get("status") != "candidate":
        raise ValueError(f"{label} must be a v0.1.0 candidate")
    ids = value.get("event_ids")
    dets = value.get("detection_ids")
    reasons = value.get("correlation_reasons")
    if (not isinstance(ids, list) or not ids
            or any(not isinstance(v, str) or not v.strip() for v in ids)
            or len(ids) != len(set(ids))):
        raise ValueError(f"{label} has invalid Event IDs")
    if (not isinstance(dets, list)
            or any(not isinstance(v, str) or not v.strip() for v in dets)
            or len(dets) != len(set(dets))):
        raise ValueError(f"{label} has invalid Detection IDs")
    if not isinstance(reasons, list):
        raise ValueError(f"{label} has invalid Reasons")
    indexed = {}
    for reason in reasons:
        if not isinstance(reason, dict) or set(reason) != {"reason_id", "description", "event_ids"}:
            raise ValueError(f"{label} has invalid Reason")
        rid, description, refs = reason["reason_id"], reason["description"], reason["event_ids"]
        if (not isinstance(rid, str) or not rid.strip() or rid in indexed
                or not isinstance(description, str) or not description.strip()
                or not isinstance(refs, list) or not refs
                or any(not isinstance(v, str) or not v.strip() for v in refs)
                or len(refs) != len(set(refs)) or not set(refs).issubset(ids)):
            raise ValueError(f"{label} has invalid Reason references")
        indexed[rid] = reason
    return incident_id, set(ids), set(dets), indexed


def select_incident_candidates(
    http_only: Sequence[Mapping[str, Any]],
    integrated: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Suppress a redundant HTTP-only candidate only when its entire evidence
    and exact HTTP Reason are contained in one integrated candidate.

    Any unexplained overlap is rejected, not silently merged. The caller must
    externally verify the Run evidence before constructing integrated entries.
    """
    if not isinstance(http_only, (list, tuple)) or not isinstance(integrated, (list, tuple)):
        raise ValueError("candidate collections must be lists or tuples")
    all_records = []
    seen_ids = set()
    for group, label in ((http_only, "HTTP"), (integrated, "integrated")):
        for candidate in group:
            iid, events, detections, reasons = _record(candidate, label)
            if iid in seen_ids:
                raise ValueError("duplicate Incident ID")
            seen_ids.add(iid)
            all_records.append((label, candidate, events, detections, reasons))
    # Two integrated candidates sharing evidence are not independently safe
    # to save until a multi-candidate policy has been reviewed.
    for i, left in enumerate(all_records):
        for right in all_records[i + 1:]:
            if left[0] == right[0] == "integrated" and left[2] & right[2]:
                raise ValueError("overlapping integrated candidates")
    result = [entry for entry in all_records if entry[0] == "integrated"]
    for entry in (e for e in all_records if e[0] == "HTTP"):
        _, candidate, events, detections, reasons = entry
        if len(reasons) != 1:
            raise ValueError("HTTP-only candidate requires exactly one Reason")
        matches = [
            other for other in result
            if events.issubset(other[2])
            and detections.issubset(other[3])
            and all(other[4].get(rid) == reason for rid, reason in reasons.items())
        ]
        overlaps = [other for other in result if events & other[2]]
        if len(matches) == 1 and len(overlaps) == 1:
            continue  # Exact nested evidence: prefer the integrated candidate.
        if overlaps:
            raise ValueError("HTTP candidate overlaps integrated evidence without exact containment")
        if any(events & other[2] for other in all_records if other is not entry and other[0] == "HTTP"):
            raise ValueError("overlapping HTTP-only candidates")
        result.append(entry)
    return [dict(e[1]) for e in sorted(result, key=lambda e: e[1]["incident_id"])]
