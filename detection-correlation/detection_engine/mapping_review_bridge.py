"""Opt-in private RAW mapping review bridge; no automatic review or persistence."""
from __future__ import annotations

from collections import Counter
import hashlib
from pathlib import Path
import stat

from app.ingestion.event_identity import generate_event_id
from app.ingestion.pipeline import _build_record_locator
from .audit_socket_evidence import read_audit_observations
from .host import ServiceIdentity, detect_det003
from .outbound import ReviewedOutboundEndpoint, detect_det004
from .process_socket_mapping import _text
from .socket_flow_mapping import compare_socket_flow
from .child_flow_mapping import compare_child_flow
from .scenario_b_raw_workflow import SOURCES, prepare_raw_exports
from .scenario_b_replay import _canonical, _digest
from .scenario_b_workflow import build_run_package
from .recon_web import _validate_manifest, _index
from .web_host import event_fingerprint
from .host_outbound import _reviewed_pairs, correlate_host_outbound

LIMIT = 1024 * 1024
_APPROVAL = {"schema_version", "run_id", "preview_sha256", "review_sha256", "review_ref"}


def _snapshots(paths):
    if set(paths) != set(SOURCES):
        raise ValueError("Exactly three RAW exports required")
    result = {}
    for source in SOURCES:
        path = Path(paths[source])
        if not stat.S_ISREG(path.stat().st_mode):
            raise ValueError("Regular RAW export required")
        with path.open("rb") as stream:
            data = stream.read(LIMIT + 1)
        if not 0 < len(data) <= LIMIT:
            raise ValueError("Bounded nonempty RAW export required")
        result[source] = data
    return result


def _prepare(paths, source_ids, *, auditd_host, prepared, process_evidence,
             flow_evidence, identity, endpoint, lineage_evidence=None):
    if not isinstance(identity, dict) or not isinstance(endpoint, dict):
        raise ValueError("Explicit policies required")
    service = ServiceIdentity(**identity)
    target = ReviewedOutboundEndpoint(**endpoint)
    before = _snapshots(paths)
    current = prepare_raw_exports(paths, source_ids, auditd_host=auditd_host)
    if (not isinstance(prepared, dict) or _canonical(current) != _canonical(prepared)
            or current["status"] != "review_required"
            or current["raw_sha256"] != {k: hashlib.sha256(v).hexdigest() for k, v in before.items()}
            or service.source_id != source_ids["auditd"] or service.host != auditd_host
            or target.source_id != source_ids["suricata"]):
        raise ValueError("Prepared export or policy differs")
    # Existing Suricata ingestion uses splitlines(); phase 3 uses physical LF
    # lines. Reject alternate line separators instead of binding a wrong row.
    text = before["suricata"].decode("utf-8")
    physical = text.replace("\r\n", "\n").split("\n")
    if physical[-1] == "":
        physical.pop()
    if text.splitlines() != physical:
        raise ValueError("Unsupported EVE line boundary")
    if lineage_evidence is None:
        mapping = compare_socket_flow(
            before["auditd"], before["suricata"], source_id=service.source_id,
            host=auditd_host, process_evidence=process_evidence, evidence=flow_evidence)
    else:
        mapping = compare_child_flow(
            before["auditd"], before["suricata"], source_id=service.source_id,
            host=auditd_host, process_evidence=process_evidence, flow_evidence=flow_evidence,
            lineage_evidence=lineage_evidence)
    if mapping["flow_source_id"] != target.source_id:
        raise ValueError("Flow mapping source differs")
    observations = {o["serial"]: o for o in read_audit_observations(
        before["auditd"], source_id=service.source_id, host=auditd_host)["observations"]}
    events = current["events"]
    by_id = _index(events, "event_id")
    pairs, blocked = [], Counter(mapping["blockers"])
    # A missing tuple for any supported connect can hide a competitor.
    connect_ids = {serial for serial, o in observations.items() if o["kind"] == "connect"}
    tuple_ids = {m["connect_serial"] for m in flow_evidence["mappings"]}
    if connect_ids != tuple_ids:
        blocked["incomplete_connect_tuple_coverage"] += len(connect_ids - tuple_ids)
    else:
        for candidate in mapping["candidates"]:
            exec_serial, flow_line = candidate["exec_serial"], candidate["flow_line"]
            exec_line = observations[exec_serial]["record_lines"][0]
            hid = generate_event_id(service.source_id, f"line:{exec_line}")
            fid = generate_event_id(target.source_id, f"line:{flow_line}")
            h, f = by_id.get(hid), by_id.get(fid)
            if (h is None or f is None
                    or h["raw_ref"]["source_id"] != service.source_id
                    or f["raw_ref"]["source_id"] != target.source_id
                    or h["raw_ref"]["record_locator"] != _build_record_locator(Path(paths["auditd"]), exec_line)
                    or f["raw_ref"]["record_locator"] != _build_record_locator(Path(paths["suricata"]), flow_line)
                    or h["source_type"] != "auditd"
                    or h["source_fields"].get("audit_serial") != exec_serial
                    or f["source_type"] != "suricata"
                    or f["source_fields"].get("flow_id") != candidate["flow_id"]):
                raise ValueError("Mapping does not bind to regenerated Event")
            if detect_det003(h, identity=service) is None or detect_det004(f, endpoint=target) is None:
                blocked["stage_rule_not_matched"] += 1
                continue
            pairs.append({
                "host_event_id": hid, "outbound_event_id": fid,
                "host_event_sha256": event_fingerprint(h),
                "outbound_event_sha256": event_fingerprint(f),
                "mapping": candidate,
            })
    if _snapshots(paths) != before:
        raise ValueError("RAW export changed")
    preview = {
        "schema_version": "1.0", "run_id": mapping["run_id"],
        "prepared_sha256": _digest(current),
        "process_evidence_sha256": _digest(process_evidence),
        "flow_evidence_sha256": _digest(flow_evidence),
        "identity": dict(identity), "endpoint": dict(endpoint),
        "pairs": sorted(pairs, key=lambda p: (p["host_event_id"], p["outbound_event_id"])),
        "blockers": dict(sorted(blocked.items())),
        "review_created": False, "external_witness_authenticated": False,
        "capture_completeness_verified": False, "database_written": False,
    }
    if lineage_evidence is not None:
        preview["lineage_evidence_sha256"] = mapping["lineage_evidence_sha256"]
        preview["mapping_mode"] = "direct_child"
    return current, preview


def prepare_mapping_review(paths, source_ids, *, auditd_host, prepared,
                           process_evidence, flow_evidence, identity, endpoint,
                           lineage_evidence=None):
    """Private preview of stage-eligible mapped Event pairs, not reviewed links."""
    return _prepare(paths, source_ids, auditd_host=auditd_host, prepared=prepared,
                    process_evidence=process_evidence, flow_evidence=flow_evidence,
                    identity=identity, endpoint=endpoint, lineage_evidence=lineage_evidence)[1]


def analyze_mapping_reviewed_run(paths, source_ids, *, auditd_host, prepared,
                                 process_evidence, flow_evidence, preview, review,
                                 approval, detected_at=None, lineage_evidence=None):
    """Rebuild preview, bind independent review, invoke existing gates and workflow.

    Exact pair membership required; do not select a favorable subset of
    competing candidates. Approval is a separate caller-reviewed attestation,
    not a signature or authentication. Existing non-mapping workflows remain
    available and do not enforce this optional stricter contract.
    """
    if not isinstance(review, dict) or not isinstance(preview, dict):
        raise ValueError("Preserved preview and independent review required")
    current, actual = _prepare(
        paths, source_ids, auditd_host=auditd_host, prepared=prepared,
        process_evidence=process_evidence, flow_evidence=flow_evidence,
        identity=review.get("identity"), endpoint=review.get("endpoint"),
        lineage_evidence=lineage_evidence)
    if _canonical(preview) != _canonical(actual):
        raise ValueError("Mapping preview differs from replay")
    attested = _validate_manifest(review.get("verified_run"))
    events = current["events"]
    by_id = _index(events, "event_id")
    if attested is None or attested[0] != actual["run_id"] or attested[1] != set(by_id):
        raise ValueError("Mapping Run membership differs")
    if (not isinstance(approval, dict) or set(approval) != _APPROVAL
            or approval["schema_version"] != "1.0" or approval["run_id"] != actual["run_id"]
            or not _text(approval["review_ref"])
            or approval["preview_sha256"] != _digest(actual)
            or approval["review_sha256"] != _digest(review)):
        raise ValueError("Independent mapping review snapshot required")
    links = review.get("host_outbound_links")
    pairs = _reviewed_pairs(links, attested[0], attested[1], by_id)
    expected = [(p["host_event_id"], p["outbound_event_id"]) for p in actual["pairs"]]
    if not isinstance(links, list) or sorted(pairs) != sorted(expected):
        raise ValueError("Reviewed links differ from complete mapping pair set")
    package = build_run_package(events, review, detected_at=detected_at)
    reasons = correlate_host_outbound(
        events, package["report"]["detections"], identity=ServiceIdentity(**review["identity"]),
        endpoint=ReviewedOutboundEndpoint(**review["endpoint"]), verified_run=review["verified_run"],
        reviewed_links=links)
    if len(reasons) != package["diagnostics"]["stage_candidate_counts"]["CORR-HOST-OUTBOUND"]:
        raise ValueError("Mapping gate differs from workflow")
    return {
        "schema_version": "1.0", "mapping_preview_sha256": _digest(actual),
        "approval_sha256": _digest(approval), "review_sha256": _digest(review),
        "host_outbound_reasons": reasons, "workflow": package,
        "external_review_authenticated": False, "capture_completeness_verified": False,
        "database_written": False,
    }
