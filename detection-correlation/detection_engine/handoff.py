"""Prepare an inferred HTTP correlation reason for the existing Incident contract.

This module does not create, persist, or confirm an Incident. A cross-source
observation candidate is not evidence of two attacks or a successful attack.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from .correlation import REASON_VERSION, RULE_ID


def _ids(value: object, field: str, *, exactly: int | None = None) -> list[str]:
    if (
        not isinstance(value, list)
        or (exactly is not None and len(value) != exactly)
        or not value
        or any(not isinstance(item, str) or not item.strip() for item in value)
    ):
        raise ValueError(f"{field} must contain valid non-empty string IDs")
    if len(set(value)) != len(value):
        raise ValueError(f"{field} must not contain duplicate IDs")
    return value


def prepare_incident_reason(
    candidate: Mapping[str, Any],
    *,
    incident_event_ids: list[str],
    incident_detection_ids: list[str],
) -> dict[str, Any]:
    """Return only the fields accepted by Incident.correlation_reasons.

    A caller must first choose and validate the Incident's Event and Detection
    members. This adapter cannot decide whether to create an Incident.

    Backend v0.1.0 stores only reason_id, description, event_ids. It cannot
    round-trip evidence_kind, matching_criteria, or limitations; preserve the
    original candidate for analysis, and never present this reason as observed.
    """
    if not isinstance(candidate, Mapping):
        raise TypeError("candidate must be a mapping")
    if (
        candidate.get("reason_version") != REASON_VERSION
        or candidate.get("relation_type") != "candidate_same_http_request"
        or candidate.get("evidence_kind") != "inferred"
    ):
        raise ValueError("unsupported or non-inferred correlation candidate")

    event_ids = _ids(candidate.get("event_ids"), "candidate.event_ids", exactly=2)
    detection_ids = _ids(
        candidate.get("detection_ids"), "candidate.detection_ids", exactly=2
    )
    members = _ids(incident_event_ids, "incident_event_ids")
    detections = _ids(incident_detection_ids, "incident_detection_ids")
    if not set(event_ids).issubset(members):
        raise ValueError("candidate references Events outside the Incident")
    if not set(detection_ids).issubset(detections):
        raise ValueError("candidate references Detections outside the Incident")

    reason_id = candidate.get("reason_id")
    description = candidate.get("description")
    if not isinstance(reason_id, str) or not reason_id.strip():
        raise ValueError("candidate.reason_id must be a non-empty string")
    if not isinstance(description, str) or not description.strip():
        raise ValueError("candidate.description must be a non-empty string")

    expected_digest = hashlib.sha256(
        json.dumps(
            [REASON_VERSION, RULE_ID, *sorted(event_ids)],
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    if reason_id != "corr_" + expected_digest:
        raise ValueError("candidate.reason_id does not match its Events")

    return {
        "reason_id": reason_id,
        "description": "[inferred] " + description,
        "event_ids": list(event_ids),
    }
