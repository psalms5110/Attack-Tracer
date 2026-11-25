"""Non-destructive, incident-scoped Reason storage handoff proposal.

The canonical producer preview is not a database record. This adapter
replays it and projects storage IDs without changing canonical evidence IDs.
No database writes, updates, migrations, or provenance authentication.
"""
from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
import hashlib
import json
from typing import Any

from .scenario_b_attack_path import build_scenario_b_attack_path
from .web_host import event_fingerprint
from .recon_web import _utc

POLICY = "scenario_b_incident_scoped_reason_v0.1.0"


def _storage_reason_id(incident_id: str, canonical_reason_id: str) -> str:
    key = json.dumps([POLICY, incident_id, canonical_reason_id],
                     ensure_ascii=False, separators=(",", ":"))
    return "corr_" + hashlib.sha256(key.encode("utf-8")).hexdigest()


def prepare_scenario_b_storage(preview: Mapping[str, Any], **inputs: Any) -> dict[str, Any]:
    """Build a storage projection from the full independently reviewed inputs.

    This is an opt-in proposal for full Scenario B only. Existing partial
    Incidents, canonical Reason IDs and their sidecars are left untouched.
    The caller must retain the canonical preview and separate binding record.
    Do not pass this record into the legacy Recon-Web provenance adapter.
    """
    # The graph builder first regenerates and checks the entire preview.
    path = build_scenario_b_attack_path(preview, **inputs)
    incident = deepcopy(preview["incident"])
    iid = incident["incident_id"]
    reasons = incident["correlation_reasons"]
    canonical_ids = {reason["reason_id"] for reason in reasons}
    mapping = {rid: _storage_reason_id(iid, rid) for rid in canonical_ids}
    if len(set(mapping.values())) != len(mapping) or canonical_ids.intersection(mapping.values()):
        raise ValueError("storage Reason identity collision")
    bindings = []
    for reason in reasons:
        original = deepcopy(reason)
        canonical_id = original["reason_id"]
        reason["reason_id"] = mapping[canonical_id]
        bindings.append({
            "canonical_reason_id": canonical_id,
            "storage_reason_id": reason["reason_id"],
            "canonical_reason_sha256": event_fingerprint(original),
            "storage_reason_sha256": event_fingerprint(reason),
        })
    reasons.sort(key=lambda reason: reason["reason_id"])
    bindings.sort(key=lambda binding: binding["canonical_reason_id"])
    reason_index = {reason["reason_id"]: reason for reason in reasons}
    for edge in path["edges"]:
        canonical_id = edge["reason_id"]
        if canonical_id is None:
            if edge["evidence_kind"] != "observed":
                raise ValueError("inferred edge without Reason")
            continue
        if canonical_id not in mapping:
            raise ValueError("unknown graph Reason")
        edge["reason_id"] = mapping[canonical_id]
        if not set(edge["event_ids"]) <= set(reason_index[edge["reason_id"]]["event_ids"]):
            raise ValueError("edge outside storage Reason evidence")
    binding = {
        "policy": POLICY,
        "incident_id": iid,
        "reason_bindings": bindings,
        "canonical_recon_provenance": deepcopy(preview["unpersisted_recon_provenance_record"]),
        "canonical_stage_records": deepcopy(preview["unpersisted_stage_records"]),
    }
    binding["binding_sha256"] = event_fingerprint(binding)
    return {"incident": incident, "attack_path": path,
            "unpersisted_reason_binding": binding}


def verify_scenario_b_storage(bundle: Mapping[str, Any], *,
                              preview: Mapping[str, Any], **inputs: Any) -> bool:
    """Verify the whole producer-side handoff by regeneration, not hashes alone."""
    if not isinstance(bundle, Mapping) or dict(bundle) != prepare_scenario_b_storage(preview, **inputs):
        raise ValueError("storage handoff differs from regenerated projection")
    return True


def _ordered_ids(value):
    if (not isinstance(value, list) or any(not isinstance(x, str) or not x.strip() for x in value)
            or len(set(value)) != len(value)):
        raise ValueError("invalid retrieved reference membership")
    return sorted(value)


def _incident_comparison(incident):
    """Normalize only ordering and UTC timestamp formatting used by the DB."""
    if not isinstance(incident, Mapping):
        raise ValueError("invalid retrieved Incident")
    result = deepcopy(dict(incident))
    for field in ("event_ids", "detection_ids"):
        result[field] = _ordered_ids(result.get(field))
    for field in ("start_time", "end_time"):
        result[field] = _utc(result.get(field))
    reasons = result.get("correlation_reasons")
    if not isinstance(reasons, list):
        raise ValueError("invalid retrieved Reasons")
    reason_ids = []
    for reason in reasons:
        if not isinstance(reason, dict) or set(reason) != {"reason_id", "description", "event_ids"}:
            raise ValueError("invalid retrieved Reason")
        reason_ids.append(reason["reason_id"])
        reason["event_ids"] = _ordered_ids(reason["event_ids"])
    _ordered_ids(reason_ids)
    reasons.sort(key=lambda reason: reason["reason_id"])
    return result


def verify_loaded_scenario_b_storage(
    incident: Mapping[str, Any], attack_path: Mapping[str, Any],
    *, bundle: Mapping[str, Any], preview: Mapping[str, Any], **inputs: Any,
) -> bool:
    """Check the initial insert readback using original verified producer inputs.

    Existing repository sorts Incident memberships; JSONB graph array order
    is expected to survive. Subsequent review edits/status changes are outside
    this initial insert verification contract. No DB access is performed.
    """
    verify_scenario_b_storage(bundle, preview=preview, **inputs)
    if (_incident_comparison(incident) != _incident_comparison(bundle["incident"])
            or not isinstance(attack_path, Mapping)
            or dict(attack_path) != bundle["attack_path"]):
        raise ValueError("retrieved Incident or Attack Path differs from handoff")
    return True
