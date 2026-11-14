"""Proposed persistence handoff for an already checked Recon-Web provenance.

No database writes, migration, sensitive raw logs, or source attestation.
Backend must review storage and transaction policy before integration.
"""
from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from typing import Any

from .provenance_roundtrip import verify_loaded_incident_provenance

_ROW_KEYS = frozenset({
    "incident_id", "reason_id", "schema_version", "reason_version",
    "relation_type", "evidence_kind", "event_ids", "detection_ids",
    "matching_criteria", "limitations", "backend_reason_sha256",
    "record_sha256",
})


def prepare_provenance_storage_handoff(
    incident: Mapping[str, Any], sidecar: Mapping[str, Any]
) -> dict[str, Any]:
    """Return a strictly whitelisted row proposal, not a persisted record.

    Both inputs must match the existing Reason hash and Incident references.
    Reject unknown sidecar keys and refuse to infer missing evidence.
    """
    if not isinstance(sidecar, Mapping):
        raise ValueError("sidecar must be an object")
    if set(sidecar) != _ROW_KEYS:
        raise ValueError("unexpected provenance storage fields")
    verify_loaded_incident_provenance(incident, sidecar)
    return deepcopy({key: sidecar[key] for key in sorted(_ROW_KEYS)})
