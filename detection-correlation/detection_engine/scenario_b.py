"""Full Scenario B candidate composition, not an Incident persistence policy."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
import hashlib
import json
from typing import Any

from .host import ServiceIdentity, detect_det003
from .outbound import ReviewedOutboundEndpoint, detect_det004
from .recon import detect_det001
from .rules import detect_det002
from .recon_web import _index, _traceable, _utc, _validate_manifest, correlate_recon_web
from .incident_integration import reconstruct_recon_web_incident
from .recon_web_handoff import prepare_recon_web_handoff
from .reason_provenance import build_reason_provenance_record, verify_reason_provenance_record
from .web_host import correlate_web_host, event_fingerprint
from .host_outbound import correlate_host_outbound

VERSION = "0.1.0"
RULES = frozenset(("DET-001", "DET-002", "DET-003", "DET-004"))


def _scoped_replay(events, detections, approved, identity, endpoint):
    """Require complete detector output under the default DET-001 policy."""
    ev = _index(events, "event_id")
    det = _index(detections, "detection_id")
    if not approved <= ev.keys():
        raise ValueError("incomplete reviewed Run Events")
    scoped = [dict(ev[eid]) for eid in sorted(approved)]
    for event in scoped:
        if event.get("schema_version") != VERSION or not _traceable(event):
            raise ValueError("invalid reviewed Event schema or traceability")
        _utc(event.get("timestamp"))
    supplied = {}
    for item in det.values():
        if item.get("rule_id") not in RULES:
            continue
        refs = item.get("event_ids")
        if (not isinstance(refs, list) or not refs
                or any(not isinstance(x, str) or not x.strip() for x in refs)
                or len(set(refs)) != len(refs)):
            raise ValueError("invalid supported Detection references")
        if not approved.intersection(refs):
            continue
        if not set(refs) <= approved:
            raise ValueError("Detection crosses reviewed Run boundary")
        _utc(item.get("detected_at"))
        supplied[item["detection_id"]] = dict(item)
    expected = detect_det001(scoped)
    for event in scoped:
        for result in (detect_det002(event), detect_det003(event, identity=identity),
                       detect_det004(event, endpoint=endpoint)):
            if result is not None:
                expected.append(result)
    generated = _index(expected, "detection_id")
    if supplied.keys() != generated.keys():
        raise ValueError("incomplete or unexpected reviewed Run Detection set")
    for did, item in supplied.items():
        # Creation time is not evidence time; the stage gates replay with
        # the supplied timestamp. All other fields must be exact.
        actual = dict(generated[did], detected_at=item["detected_at"])
        if item != actual:
            raise ValueError("Detection differs from full Run replay")
    return scoped, [supplied[did] for did in sorted(supplied)]


STAGE_NAMES = ("CORR-RECON-WEB", "CORR-WEB-HOST", "CORR-HOST-OUTBOUND")


def _stage_candidates(common, *, identity, endpoint, web_host_links, host_outbound_links,
                      recon_window_seconds=1800.0, web_host_window_seconds=60.0,
                      host_outbound_window_seconds=60.0):
    """Run the same three existing gates for reconstruction and diagnostics."""
    return (
        correlate_recon_web(**common, window_seconds=recon_window_seconds),
        correlate_web_host(**common, identity=identity, reviewed_links=web_host_links,
                           window_seconds=web_host_window_seconds),
        correlate_host_outbound(**common, identity=identity, endpoint=endpoint,
                                reviewed_links=host_outbound_links,
                                window_seconds=host_outbound_window_seconds),
    )


def _composition_blockers(stages):
    """Describe emitted-candidate cardinality and shared anchors, not raw causes."""
    blockers = []
    for name, stage in zip(STAGE_NAMES, stages):
        if len(stage) != 1:
            blockers.append({"stage": name, "code": "no_emitted_candidate" if not stage
                             else "multiple_emitted_candidates"})
    if blockers:
        return blockers
    for name, left, right in (
        ("RECON-WEB/HOST", stages[0][0], stages[1][0]),
        ("WEB-HOST/OUTBOUND", stages[1][0], stages[2][0]),
    ):
        if (left["event_ids"][-1] != right["event_ids"][0]
                or left["detection_ids"][-1] != right["detection_ids"][0]):
            blockers.append({"stage": name, "code": "disconnected_anchor"})
    return blockers


def reconstruct_scenario_b(
    events: Sequence[Mapping[str, Any]],
    detections: Sequence[Mapping[str, Any]],
    *,
    identity: ServiceIdentity,
    endpoint: ReviewedOutboundEndpoint,
    verified_run: Mapping[str, Any],
    web_host_links: Sequence[Mapping[str, Any]] = (),
    host_outbound_links: Sequence[Mapping[str, Any]] = (),
    http_candidate: Mapping[str, Any] | None = None,
    recon_window_seconds: float = 1800.0,
    web_host_window_seconds: float = 60.0,
    host_outbound_window_seconds: float = 60.0,
) -> dict[str, Any] | None:
    """Return at most one complete four-stage preview per reviewed Run.

    No arbitrary selection among multiple candidates. Partial chains remain
    available through the independent existing modules, not this function.
    """
    if not isinstance(identity, ServiceIdentity) or not isinstance(endpoint, ReviewedOutboundEndpoint):
        raise TypeError("reviewed identity and endpoint required")
    attested = _validate_manifest(verified_run)
    if attested is None:
        raise ValueError("reviewed Run required")
    _, approved = attested
    scoped, scoped_dets = _scoped_replay(events, detections, approved, identity, endpoint)
    common = dict(events=scoped, detections=scoped_dets, verified_run=verified_run)
    stages = _stage_candidates(
        common, identity=identity, endpoint=endpoint, web_host_links=web_host_links,
        host_outbound_links=host_outbound_links, recon_window_seconds=recon_window_seconds,
        web_host_window_seconds=web_host_window_seconds,
        host_outbound_window_seconds=host_outbound_window_seconds,
    )
    if _composition_blockers(stages):
        return None
    rw, wh, ho = (stage[0] for stage in stages)
    base = reconstruct_recon_web_incident(
        rw, **common, http_candidate=http_candidate, window_seconds=recon_window_seconds,
    )["incident"]
    new_events = [wh["event_ids"][-1], ho["event_ids"][-1]]
    new_dets = [wh["detection_ids"][-1], ho["detection_ids"][-1]]
    if (len(set(new_events)) != 2 or set(new_events).intersection(base["event_ids"])
            or len(set(new_dets)) != 2 or set(new_dets).intersection(base["detection_ids"])):
        raise ValueError("unexpected stage membership overlap")
    index = _index(scoped, "event_id")
    members = sorted([*base["event_ids"], *new_events],
                     key=lambda eid: (_utc(index[eid]["timestamp"]), eid))
    detection_members = sorted([*base["detection_ids"], *new_dets])
    reasons = deepcopy(base["correlation_reasons"])
    for candidate in (wh, ho):
        reasons.append({"reason_id": candidate["reason_id"],
                        "description": "[inferred] " + candidate["description"],
                        "event_ids": list(candidate["event_ids"])})
    reasons.sort(key=lambda reason: reason["reason_id"])
    reason_ids = [reason["reason_id"] for reason in reasons]
    if len(set(reason_ids)) != len(reason_ids):
        raise ValueError("duplicate Reason identity")
    digest = hashlib.sha256(json.dumps(
        [VERSION, "candidate_full_scenario_b", reason_ids, sorted(members), detection_members],
        separators=(",", ":"),
    ).encode("utf-8")).hexdigest()
    incident = {
        "schema_version": VERSION, "incident_id": "inc_" + digest,
        "title": "Review candidate: Recon, Web, Host and Outbound observations",
        "status": "candidate", "start_time": index[members[0]]["timestamp"],
        "end_time": index[members[-1]]["timestamp"], "severity": None, "confidence": None,
        "event_ids": members, "detection_ids": detection_members, "correlation_reasons": reasons,
    }
    # Existing Recon-Web sidecar stays compatible and is bound to the NEW ID.
    handoff = prepare_recon_web_handoff(
        rw, **common, incident_event_ids=members, incident_detection_ids=detection_members,
        window_seconds=recon_window_seconds,
    )
    recon_record = build_reason_provenance_record(incident["incident_id"], handoff)
    verify_reason_provenance_record(recon_record, handoff["backend_reason"],
                                    incident_id=incident["incident_id"])
    by_reason = {reason["reason_id"]: reason for reason in reasons}
    # Preview-only records, deliberately not passed to the existing
    # Recon-Web-only provenance storage or round-trip adapters.
    stage_records = []
    for candidate in (wh, ho):
        record = {
            "record_type": "scenario_b_stage_preview_v0.1.0",
            "incident_id": incident["incident_id"],
            "candidate": deepcopy(candidate),
            "backend_reason_sha256": event_fingerprint(by_reason[candidate["reason_id"]]),
        }
        stage_records.append({**record, "record_sha256": event_fingerprint(record)})
    return {"incident": incident, "unpersisted_recon_provenance_record": recon_record,
            "unpersisted_stage_records": stage_records}


def verify_scenario_b_preview(preview: Mapping[str, Any], **inputs) -> bool:
    """Regenerate the producer preview from original reviewed inputs.

    This is not verification of a DB-retrieved object, signature or evidence
    authenticity. A caller must supply the independently reviewed originals.
    """
    if not isinstance(preview, Mapping):
        raise ValueError("preview must be an object")
    actual = reconstruct_scenario_b(**inputs)
    if actual is None or dict(preview) != actual:
        raise ValueError("Scenario B preview differs from regenerated result")
    return True
