"""Offline, loss-aware sidecar proposal for an inferred Recon->Web reason.

This is NOT the Backend persistence implementation or a trusted evidence archive.
The hash can detect accidental corruption only; it is not a signature or proof
that a Lab reviewer actually verified the source evidence.
"""
from __future__ import annotations

from collections.abc import Mapping
import hashlib
import json
import math
import re
from typing import Any

VERSION = "0.1.0"
RELATION = "candidate_recon_precedes_web"
LIMITATIONS = (
    "The verified-run manifest is an external review assertion, not cryptographic proof.",
    "Suricata flow timestamps may reflect reporting time, not scan start.",
    "Observed ordering and network endpoints do not prove attack causality.",
)
_REASON_KEYS = {"reason_id", "description", "event_ids"}
_META_KEYS = {
    "reason_id", "reason_version", "relation_type", "evidence_kind",
    "detection_ids", "matching_criteria", "limitations",
}
_CRITERIA_KEYS = {
    "observed_gap_seconds", "window_seconds", "verified_run_scope",
    "network_endpoints_equal",
}
_RECORD_KEYS = {
    "schema_version", "incident_id", "reason_id", "reason_version",
    "relation_type", "evidence_kind", "event_ids", "detection_ids",
    "matching_criteria", "limitations", "backend_reason_sha256",
    "record_sha256",
}
_ID_PATTERN = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
_HASH_PATTERN = re.compile(r"^[a-f0-9]{64}$")


def _digest(data: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        data, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _ids(value: object, field: str, *, minimum: int) -> list[str]:
    if (not isinstance(value, list) or len(value) < minimum
            or any(not isinstance(v, str) or not _ID_PATTERN.fullmatch(v) for v in value)
            or len(set(value)) != len(value)):
        raise ValueError(f"invalid {field}")
    return value


def _validate_reason(reason: object) -> dict[str, Any]:
    if not isinstance(reason, Mapping) or set(reason) != _REASON_KEYS:
        raise ValueError("invalid Backend reason fields")
    reason_id = reason["reason_id"]
    if not isinstance(reason_id, str) or not re.fullmatch(r"corr_[a-f0-9]{64}", reason_id):
        raise ValueError("invalid correlation reason identity")
    desc = reason["description"]
    if not isinstance(desc, str) or not desc.startswith("[inferred] ") or len(desc) > 2000:
        raise ValueError("reason must be an inferred description")
    _ids(reason["event_ids"], "Backend reason event_ids", minimum=5)
    return dict(reason)


def _validate_metadata(meta: object) -> dict[str, Any]:
    if not isinstance(meta, Mapping) or set(meta) != _META_KEYS:
        raise ValueError("invalid provenance metadata fields")
    if (meta["reason_version"] != VERSION or meta["relation_type"] != RELATION
            or meta["evidence_kind"] != "inferred"):
        raise ValueError("unsupported provenance type")
    _ids(meta["detection_ids"], "provenance detection_ids", minimum=2)
    if len(meta["detection_ids"]) != 2:
        raise ValueError("Recon-Web requires exactly two Detections")
    criteria = meta["matching_criteria"]
    if not isinstance(criteria, Mapping) or set(criteria) != _CRITERIA_KEYS:
        raise ValueError("unexpected matching criteria")
    gap = criteria["observed_gap_seconds"]
    window = criteria["window_seconds"]
    if (any(isinstance(x, bool) or not isinstance(x, (float, int)) or not math.isfinite(x)
            for x in (gap, window))
            or not 0 <= gap <= window <= 3600
            or criteria["verified_run_scope"] is not True
            or criteria["network_endpoints_equal"] is not True):
        raise ValueError("invalid matching criteria")
    if meta["limitations"] != list(LIMITATIONS):
        raise ValueError("unapproved or unredacted limitations")
    return dict(meta)


def build_reason_provenance_record(
    incident_id: str,
    handoff: Mapping[str, Any],
) -> dict[str, Any]:
    """Build a *non-persisted* sidecar record tied to one Backend Reason.

    Caller must first get the handoff from prepare_recon_web_handoff(), which
    regenerates and verifies its original Correlation candidate.
    """
    if not isinstance(incident_id, str) or not _ID_PATTERN.fullmatch(incident_id):
        raise ValueError("invalid incident_id")
    if not isinstance(handoff, Mapping) or set(handoff) != {"backend_reason", "unpersisted_provenance"}:
        raise ValueError("invalid handoff result fields")
    reason = _validate_reason(handoff["backend_reason"])
    meta = _validate_metadata(handoff["unpersisted_provenance"])
    if reason["reason_id"] != meta["reason_id"]:
        raise ValueError("Reason ID mismatch")
    payload = {
        "schema_version": VERSION,
        "incident_id": incident_id,
        "reason_id": reason["reason_id"],
        "reason_version": meta["reason_version"],
        "relation_type": meta["relation_type"],
        "evidence_kind": meta["evidence_kind"],
        "event_ids": list(reason["event_ids"]),
        "detection_ids": list(meta["detection_ids"]),
        "matching_criteria": dict(meta["matching_criteria"]),
        "limitations": list(meta["limitations"]),
        "backend_reason_sha256": _digest(reason),
    }
    return {**payload, "record_sha256": _digest(payload)}


def verify_reason_provenance_record(
    record: Mapping[str, Any],
    backend_reason: Mapping[str, Any],
    *,
    incident_id: str,
) -> bool:
    """Validate shape, digest and binding to a separately retrieved reason.

    This checks *consistency*, not source authenticity or DB persistence.
    """
    if not isinstance(record, Mapping) or set(record) != _RECORD_KEYS:
        raise ValueError("unexpected provenance record fields")
    if record["incident_id"] != incident_id:
        raise ValueError("Incident mismatch")
    if (not isinstance(record["record_sha256"], str)
            or not _HASH_PATTERN.fullmatch(record["record_sha256"])):
        raise ValueError("invalid record hash")
    payload = {k: v for k, v in record.items() if k != "record_sha256"}
    if _digest(payload) != record["record_sha256"]:
        raise ValueError("provenance record hash mismatch")
    reason = _validate_reason(backend_reason)
    handoff = {
        "backend_reason": reason,
        "unpersisted_provenance": {
            "reason_id": record["reason_id"],
            "reason_version": record["reason_version"],
            "relation_type": record["relation_type"],
            "evidence_kind": record["evidence_kind"],
            "detection_ids": record["detection_ids"],
            "matching_criteria": record["matching_criteria"],
            "limitations": record["limitations"],
        },
    }
    regenerated = build_reason_provenance_record(incident_id, handoff)
    if regenerated != dict(record) or record["backend_reason_sha256"] != _digest(reason):
        raise ValueError("provenance does not match Backend reason")
    return True
