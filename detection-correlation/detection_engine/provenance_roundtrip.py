"""Read-only consistency check for a retrieved Incident and Recon-Web sidecar.

The Backend v0.1 repository sorts linked Event IDs during retrieval while the
original Reason digest covers the producer's Event ordering. This adapter
checks that the memberships are identical before using the sidecar's ordering
to validate the existing digest. It never writes records or proves provenance.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .reason_provenance import verify_reason_provenance_record


def verify_loaded_incident_provenance(
    incident: Mapping[str, Any],
    record: Mapping[str, Any],
) -> bool:
    """Check a separately retrieved Backend Incident against one sidecar.

    The record must already have been obtained from a trusted storage channel;
    successful SHA-256 comparison only detects inconsistent representations.
    """
    if not isinstance(incident, Mapping) or not isinstance(record, Mapping):
        raise ValueError("Incident and sidecar must be objects")
    iid = incident.get("incident_id")
    if (not isinstance(iid, str) or not iid.strip()
            or incident.get("schema_version") != "0.1.0"
            or record.get("incident_id") != iid):
        raise ValueError("Incident identity or schema mismatch")

    members = incident.get("event_ids")
    detection_members = incident.get("detection_ids")
    reasons = incident.get("correlation_reasons")
    if (not isinstance(members, list) or not members
            or any(not isinstance(v, str) or not v.strip() for v in members)
            or len(set(members)) != len(members)
            or not isinstance(detection_members, list)
            or any(not isinstance(v, str) or not v.strip() for v in detection_members)
            or len(set(detection_members)) != len(detection_members)
            or not isinstance(reasons, list)):
        raise ValueError("invalid Incident membership")

    reason_id = record.get("reason_id")
    matched = [r for r in reasons if isinstance(r, Mapping) and r.get("reason_id") == reason_id]
    if len(matched) != 1:
        raise ValueError("missing or duplicate Backend Reason")
    reason = matched[0]
    if set(reason) != {"reason_id", "description", "event_ids"}:
        raise ValueError("unexpected Backend Reason fields")
    retrieved_events = reason["event_ids"]
    expected_events = record.get("event_ids")
    expected_detections = record.get("detection_ids")
    if (not isinstance(retrieved_events, list) or not retrieved_events
            or any(not isinstance(v, str) or not v.strip() for v in retrieved_events)
            or len(set(retrieved_events)) != len(retrieved_events)
            or not isinstance(expected_events, list) or not expected_events
            or any(not isinstance(v, str) or not v.strip() for v in expected_events)
            or len(set(expected_events)) != len(expected_events)
            or not isinstance(expected_detections, list) or not expected_detections
            or any(not isinstance(v, str) or not v.strip() for v in expected_detections)
            or len(set(expected_detections)) != len(expected_detections)):
        raise ValueError("invalid Provenance references")
    if (set(retrieved_events) != set(expected_events)
            or not set(expected_events).issubset(members)
            or not set(expected_detections).issubset(detection_members)):
        raise ValueError("Incident and Provenance references differ")

    # The DB returns its association IDs sorted. Only the ordering is
    # normalized here, *after* checking exact set membership and uniqueness.
    # The original Reason hash remains tied to the producer's event order.
    producer_order_reason = {
        "reason_id": reason_id,
        "description": reason["description"],
        "event_ids": list(expected_events),
    }
    return verify_reason_provenance_record(record, producer_order_reason, incident_id=iid)
