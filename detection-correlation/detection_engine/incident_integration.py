"""Optional composition of *inferred* Recon-Web and same-request HTTP candidates.

This is a Phase 7 preview, not a DB write, incident confirmation, or
validation of the reviewer's verified-run evidence. We do not merge separate
experiments using network identity or temporal proximity alone.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import hashlib
import json
from typing import Any

from .correlation import correlate_det002
from .incident import _index, _timestamp, reconstruct_http_candidate
from .recon_web import DEFAULT_WINDOW_SECONDS
from .recon_web_handoff import prepare_recon_web_handoff
from .reason_provenance import (
    build_reason_provenance_record,
    verify_reason_provenance_record,
)
from .rules import detect_det002

VERSION = "0.1.0"


def _distinct_ids(items: object, label: str) -> list[str]:
    if (not isinstance(items, list) or not items
            or any(not isinstance(x, str) or not x.strip() for x in items)
            or len(set(items)) != len(items)):
        raise ValueError(f"invalid {label}")
    return items


def _verified_http_pair(
    candidate: Mapping[str, Any],
    *,
    event_index: Mapping[str, Mapping[str, Any]],
    detection_index: Mapping[str, Mapping[str, Any]],
    attested_event_ids: set[str],
) -> dict[str, Any]:
    """Validate the HTTP observation pair against all DET-002s in its Run."""
    # The HTTP-only helper now checks ambiguity across *all supplied* data.
    # This integrated path instead has a stronger, separate gate below: only
    # DET-002s within the externally attested Run may affect pairing. Scope
    # the initial reconstruction to the selected pair to avoid rejecting
    # unrelated repository records from another Run.
    try:
        refs = candidate.get("event_ids")
        det_refs = candidate.get("detection_ids")
        if not isinstance(refs, list) or not isinstance(det_refs, list):
            raise ValueError("invalid HTTP candidate references")
        pair_events = [event_index[x] for x in refs]
        pair_detections = [detection_index[x] for x in det_refs]
    except (KeyError, TypeError) as exc:
        raise ValueError("HTTP pair references missing Event or Detection") from exc
    pair = reconstruct_http_candidate(
        candidate, events=pair_events, detections=pair_detections,
    )
    if not set(pair["event_ids"]).issubset(attested_event_ids):
        raise ValueError("HTTP pair is not fully covered by verified Run")

    pair_events = [event_index[x] for x in pair["event_ids"]]
    nginx_events = [e for e in pair_events if e.get("source_type") == "nginx"]
    suricata_events = [e for e in pair_events if e.get("source_type") == "suricata"]
    if len(nginx_events) != 1 or len(suricata_events) != 1:
        raise ValueError("HTTP pair must contain one event from each source")
    for ev in pair_events:
        raw_ref = ev.get("raw_ref")
        if (not isinstance(raw_ref, Mapping)
                or any(not isinstance(raw_ref.get(k), str) or not raw_ref[k].strip()
                       for k in ("source_id", "record_locator"))):
            raise ValueError("HTTP pair is missing raw evidence reference")

    for det_id in pair["detection_ids"]:
        det = detection_index[det_id]
        refs = det.get("event_ids")
        if not isinstance(refs, list) or len(refs) != 1:
            raise ValueError("HTTP DET-002 requires exactly one Event")
        regenerated = detect_det002(event_index[refs[0]])
        if (regenerated is None
                or any(det.get(field) != regenerated[field] for field in (
                    "schema_version", "detection_id", "rule_id", "rule_version",
                    "detection_type", "severity", "confidence", "reason",
                    "event_ids", "matched_fields", "assessment",
                ))):
            raise ValueError("HTTP pair Detection does not match DET-002 rule")

    # A pair can appear valid in isolation while being ambiguous in its run.
    relevant_dets = [
        d for d in detection_index.values()
        if d.get("rule_id") == "DET-002"
        and isinstance(d.get("event_ids"), list)
        and len(d["event_ids"]) == 1
        and d["event_ids"][0] in attested_event_ids
    ]
    # Fail closed if a DET-002 within the externally attested Run refers
    # to an Event absent from the supplied evidence set. Silently dropping
    # it could make an otherwise ambiguous HTTP pair look unambiguous.
    missing_ids = [
        d["event_ids"][0] for d in relevant_dets
        if d["event_ids"][0] not in event_index
    ]
    if missing_ids:
        raise ValueError("attested DET-002 references missing Event")
    relevant_events = [event_index[d["event_ids"][0]] for d in relevant_dets]
    nginx = [e for e in relevant_events if e.get("source_type") == "nginx"]
    suricata = [e for e in relevant_events if e.get("source_type") == "suricata"]
    nginx_ids = {e["event_id"] for e in nginx}
    suricata_ids = {e["event_id"] for e in suricata}
    nginx_dets = [d for d in relevant_dets if d["event_ids"][0] in nginx_ids]
    suricata_dets = [d for d in relevant_dets if d["event_ids"][0] in suricata_ids]
    matches = correlate_det002(
        nginx, suricata, nginx_dets, suricata_dets,
        window_seconds=candidate["matching_criteria"]["window_seconds"],
    )
    if dict(candidate) not in matches:
        raise ValueError("HTTP pair is ambiguous in verified Run")
    return pair


def reconstruct_recon_web_incident(
    candidate: Mapping[str, Any],
    *,
    events: Sequence[Mapping[str, Any]],
    detections: Sequence[Mapping[str, Any]],
    verified_run: Mapping[str, Any],
    http_candidate: Mapping[str, Any] | None = None,
    window_seconds: float = DEFAULT_WINDOW_SECONDS,
) -> dict[str, Any]:
    """Return {incident, unpersisted_provenance_record}; never persist either.

    The HTTP pair is *optional*. It must point to the same Suricata Web Event
    and DET-002 result as the Recon-Web link and be in the attested Run.
    """
    if not isinstance(candidate, Mapping):
        raise ValueError("Recon-Web candidate must be an object")
    if not isinstance(verified_run, Mapping):
        raise ValueError("externally reviewed verified_run is required")
    event_index = _index(events, "event_id")
    detection_index = _index(detections, "detection_id")
    recon_events = _distinct_ids(candidate.get("event_ids"), "Recon-Web event_ids")
    recon_detections = _distinct_ids(candidate.get("detection_ids"), "Recon-Web detection_ids")
    if len(recon_events) < 5 or len(recon_detections) != 2:
        raise ValueError("Recon-Web must reference at least 5 Events and 2 Detections")
    try:
        selected_events = set(recon_events)
        selected_detections = set(recon_detections)
        for item in selected_events:
            event_index[item]
        for item in selected_detections:
            detection_index[item]
    except KeyError as exc:
        raise ValueError("Recon-Web references missing Event or Detection") from exc

    attested = verified_run.get("event_ids")
    if not isinstance(attested, list) or any(not isinstance(i, str) for i in attested):
        raise ValueError("invalid verified_run event_ids")
    attested_ids = set(attested)
    pair = None
    if http_candidate is not None:
        if not isinstance(http_candidate, Mapping):
            raise ValueError("HTTP candidate must be an object")
        pair = _verified_http_pair(
            http_candidate, event_index=event_index,
            detection_index=detection_index, attested_event_ids=attested_ids,
        )
        suricata_event = next(
            eid for eid in pair["event_ids"]
            if event_index[eid].get("source_type") == "suricata"
        )
        if suricata_event != recon_events[-1]:
            raise ValueError("HTTP pair is not the Recon-Web Suricata Web Event")
        web_detection = next(
            did for did in pair["detection_ids"]
            if detection_index[did].get("event_ids") == [suricata_event]
        )
        if web_detection != recon_detections[-1]:
            raise ValueError("HTTP pair DET-002 does not match Recon-Web Web Detection")
        selected_events.update(pair["event_ids"])
        selected_detections.update(pair["detection_ids"])

    ordered_events = sorted(
        (event_index[eid] for eid in selected_events),
        key=lambda e: (_timestamp(e), e["event_id"]),
    )
    member_events = [e["event_id"] for e in ordered_events]
    member_detections = sorted(selected_detections)
    handoff = prepare_recon_web_handoff(
        candidate,
        events=list(event_index.values()),
        detections=list(detection_index.values()),
        verified_run=verified_run,
        incident_event_ids=member_events,
        incident_detection_ids=member_detections,
        window_seconds=window_seconds,
    )
    reasons = [handoff["backend_reason"]]
    if pair is not None:
        reasons.extend(pair["correlation_reasons"])
    reason_ids = [reason["reason_id"] for reason in reasons]
    if len(reason_ids) != len(set(reason_ids)):
        raise ValueError("duplicate Correlation Reason")
    reasons.sort(key=lambda reason: reason["reason_id"])
    digest = hashlib.sha256(json.dumps(
        [VERSION, "candidate_recon_web", sorted(reason_ids), sorted(member_events)],
        separators=(",", ":"),
    ).encode("utf-8")).hexdigest()
    incident = {
        "schema_version": VERSION,
        "incident_id": "inc_" + digest,
        "title": "Review candidate: observed Recon and Web indicators",
        "status": "candidate",
        "start_time": ordered_events[0]["timestamp"],
        "end_time": ordered_events[-1]["timestamp"],
        "severity": None,
        "confidence": None,
        "event_ids": member_events,
        "detection_ids": member_detections,
        "correlation_reasons": reasons,
    }
    sidecar = build_reason_provenance_record(incident["incident_id"], handoff)
    verify_reason_provenance_record(
        sidecar, handoff["backend_reason"], incident_id=incident["incident_id"],
    )
    return {
        "incident": incident,
        "unpersisted_provenance_record": sidecar,
    }
