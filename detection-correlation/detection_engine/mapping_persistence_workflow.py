"""Opt-in mapping-aware persistence; replay original private evidence before DB access.

Keep the entire independently reviewed mapping wrapper and its inputs outside
Git and the database. This path does not authenticate witnesses or change the
legacy persistence contract. Caller must choose an authorized isolated engine.
"""
from __future__ import annotations

from copy import deepcopy

from .mapping_review_bridge import analyze_mapping_reviewed_run
from .recon_web import _utc
from .scenario_b_replay import _canonical
from .scenario_b_persistence_workflow import (
    verified_handoff, _summary, insert_workflow_storage, verify_workflow_storage,
)


def _verified_inputs(paths, source_ids, *, auditd_host, prepared, process_evidence,
                     flow_evidence, preview, review, approval, mapping_result,
                     lineage_evidence=None):
    # Take a private copy of all caller-provided JSON snapshots. RAW paths
    # must refer to stable immutable exports; existing bridge rechecks bytes.
    (paths, source_ids, prepared, process_evidence, flow_evidence, preview,
     review, approval, mapping_result, lineage_evidence) = deepcopy(
        (paths, source_ids, prepared, process_evidence, flow_evidence, preview,
         review, approval, mapping_result, lineage_evidence))
    if not isinstance(mapping_result, dict):
        raise ValueError("Preserved mapping result required")
    workflow = mapping_result.get("workflow")
    if not isinstance(workflow, dict) or not isinstance(workflow.get("report"), dict):
        raise ValueError("Preserved mapping workflow required")
    stamp = workflow["report"].get("detected_at")
    if not isinstance(stamp, str):
        raise ValueError("Preserved mapping timestamp required")
    actual = analyze_mapping_reviewed_run(
        paths, source_ids, auditd_host=auditd_host, prepared=prepared,
        process_evidence=process_evidence, flow_evidence=flow_evidence,
        preview=preview, review=review, approval=approval,
        lineage_evidence=lineage_evidence, detected_at=_utc(stamp))
    if _canonical(actual) != _canonical(mapping_result):
        raise ValueError("Mapping result differs from original evidence replay")
    events = prepared["events"]
    package = actual["workflow"]
    report = verified_handoff(events, review, package)
    if not actual["host_outbound_reasons"] or preview["blockers"]:
        raise ValueError("Complete unblocked mapping evidence required")
    return dict(events=events, review=review, package=package), report


def _mapping_summary(result):
    return dict(result, mapping_evidence_replayed=True,
                mapping_evidence_persisted=False,
                external_review_authenticated=False,
                capture_completeness_verified=False)


def plan_mapping_storage(paths, source_ids, **inputs):
    """Offline plan; complete unblocked evidence only, no engine argument."""
    _, report = _verified_inputs(paths, source_ids, **inputs)
    return _mapping_summary(dict(_summary(report), status="ready_for_explicit_insert",
                                 database_written=False,
                                 incident_path_binding_verified=False))


def insert_mapping_storage(engine, *, paths, source_ids, **inputs):
    """Explicit new insert, replay original mapping before any DB interaction.

    Existing atomic insert rejects conflicting IDs. Never retry automatically.
    No mapping-specific DB columns or table are added here.
    """
    handoff, _ = _verified_inputs(paths, source_ids, **inputs)
    return _mapping_summary(insert_workflow_storage(engine, **handoff))


def verify_mapping_storage(engine, *, paths, source_ids, **inputs):
    """Replay mapping and independently read back Incident/Path/private binding.

    Not a consistent multi-table snapshot or a full Event/Detection row audit.
    No database writes. Retain the original private mapping wrapper separately.
    """
    handoff, _ = _verified_inputs(paths, source_ids, **inputs)
    return _mapping_summary(verify_workflow_storage(engine, **handoff))
