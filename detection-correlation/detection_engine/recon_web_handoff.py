"""Loss-aware handoff from a verified Recon->Web candidate to Incident v0.1.

This module does not create an Incident, write a database, or assert that a
verified-run manifest was independently audited. The caller is responsible
for verifying the manifest's provenance and selecting Incident membership.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from typing import Any

from .recon_web import correlate_recon_web, DEFAULT_WINDOW_SECONDS


def _ids(value: object, name: str) -> list[str]:
    if (not isinstance(value, list) or not value
            or any(not isinstance(v, str) or not v.strip() for v in value)
            or len(set(value)) != len(value)):
        raise ValueError(f"invalid {name}")
    return value


def prepare_recon_web_handoff(
    candidate: Mapping[str, Any],
    *,
    events: Sequence[Mapping[str, Any]],
    detections: Sequence[Mapping[str, Any]],
    verified_run: Mapping[str, Any],
    incident_event_ids: list[str],
    incident_detection_ids: list[str],
    window_seconds: float = DEFAULT_WINDOW_SECONDS,
) -> dict[str, dict[str, Any]]:
    """Revalidate one inferred candidate and produce two *separate* views.

    ``backend_reason`` contains exactly the three fields accepted by the
    current Incident v0.1.0 validator. ``unpersisted_provenance`` retains safe
    correlation semantics for separate, future storage-policy review. The
    repository/API presently cannot persist or round-trip the second view.

    An Incident member set is chosen by the caller; it may contain events
    from other stages, but must include every Event/Detection in the reason.
    """
    if not isinstance(candidate, Mapping):
        raise TypeError("candidate must be a mapping")
    if verified_run is None:
        raise ValueError("verified_run is required for Recon-Web handoff")
    members = _ids(incident_event_ids, "incident_event_ids")
    detection_members = _ids(incident_detection_ids, "incident_detection_ids")
    reason_events = _ids(candidate.get("event_ids"), "candidate.event_ids")
    reason_detections = _ids(candidate.get("detection_ids"), "candidate.detection_ids")

    # The projection must not silently attach a reason to unrelated members.
    if not set(reason_events).issubset(members):
        raise ValueError("correlation Events fall outside Incident membership")
    if not set(reason_detections).issubset(detection_members):
        raise ValueError("correlation Detections fall outside Incident membership")

    # Do not trust the candidate's fields merely because they look plausible.
    # The parent correlator checks source-specific detection rules, the
    # caller-supplied reviewed run, timestamps, endpoint identity, and 1:1
    # uniqueness. Comparison also rejects renamed or injected fields.
    actual = correlate_recon_web(
        events, detections, verified_run=verified_run,
        window_seconds=window_seconds,
    )
    matching = [item for item in actual if item["reason_id"] == candidate.get("reason_id")]
    if len(matching) != 1 or dict(candidate) != matching[0]:
        raise ValueError("candidate differs from regenerated evidence-gated correlation")

    checked = matching[0]
    if checked["evidence_kind"] != "inferred" or checked["relation_type"] != "candidate_recon_precedes_web":
        raise ValueError("only inferred Recon-Web candidate reasons are supported")

    backend_reason = {
        "reason_id": checked["reason_id"],
        "description": "[inferred] " + checked["description"],
        "event_ids": list(checked["event_ids"]),
    }
    # Not accepted as part of Incident v0.1.0; do not append to reason.
    unpersisted_provenance = {
        "reason_id": checked["reason_id"],
        "reason_version": checked["reason_version"],
        "relation_type": checked["relation_type"],
        "evidence_kind": checked["evidence_kind"],
        "detection_ids": list(checked["detection_ids"]),
        "matching_criteria": deepcopy(checked["matching_criteria"]),
        "limitations": list(checked["limitations"]),
    }
    return {"backend_reason": backend_reason, "unpersisted_provenance": unpersisted_provenance}
