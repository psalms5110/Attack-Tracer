"""Evidence-limited Attack Path projection (offline, candidate-level).

No database writes, attack confirmation, raw-log disclosure or invented stages.
A reviewed-run assertion and provenance hash are consistency inputs, not proof
of source authenticity. Caller must supply the full reviewed Run evidence set.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import ipaddress
import re
from typing import Any

from .incident import _index, _timestamp
from .reason_provenance import build_reason_provenance_record, verify_reason_provenance_record
from .recon_web import correlate_recon_web
from .recon_web_handoff import prepare_recon_web_handoff

_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
VERSION = "0.1.0"


def _ids(value, *, empty=False):
    if (not isinstance(value, list) or (not value and not empty)
            or any(not isinstance(x, str) or not _ID.fullmatch(x) for x in value)
            or len(set(value)) != len(value)):
        raise ValueError("invalid reference IDs")
    return value


def _ip(value):
    if value is None:
        return None
    if not isinstance(value, str) or "%" in value:
        raise ValueError("invalid observed IP")
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        raise ValueError("invalid observed IP") from None


def _observation(event):
    """Only the supported normalized observation types are projected."""
    source = event.get("source_type")
    category = event.get("event_category")
    action = event.get("event_action")
    if (source, category, action) == ("suricata", "network", "flow"):
        return "network_flow"
    if source in ("nginx", "suricata") and category == "web" and action == "http_request":
        if not isinstance(event.get("http"), Mapping):
            raise ValueError("HTTP observation lacks normalized HTTP fields")
        return "http_request"
    return None


def build_attack_path(
    incident: Mapping[str, Any],
    *,
    events: Sequence[Mapping[str, Any]],
    detections: Sequence[Mapping[str, Any]],
    provenance_records: Sequence[Mapping[str, Any]] = (),
    verified_run: Mapping[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Return the existing {incident_id,nodes,edges} contract or None.

    Missing provenance means observed-only, not a guessed inferred link.
    Supplied invalid provenance fails closed. Only Recon-Web inference is
    supported in v0.1; HTTP pair, Host and Outbound stage linking are deferred.
    """
    if not isinstance(incident, Mapping) or incident.get("schema_version") != VERSION:
        raise ValueError("unsupported Incident")
    incident_id = incident.get("incident_id")
    if not isinstance(incident_id, str) or not _ID.fullmatch(incident_id):
        raise ValueError("invalid Incident ID")
    members = set(_ids(incident.get("event_ids")))
    det_members = set(_ids(incident.get("detection_ids"), empty=True))
    ev_index = _index(events, "event_id")
    det_index = _index(detections, "detection_id")
    if not members <= ev_index.keys() or not det_members <= det_index.keys():
        raise ValueError("Incident references missing evidence")
    reasons = incident.get("correlation_reasons")
    if not isinstance(reasons, list):
        raise ValueError("invalid Incident Reasons")
    reason_index = _index(reasons, "reason_id")
    for reason_id, reason in reason_index.items():
        if not _ID.fullmatch(reason_id) or not set(_ids(reason.get("event_ids"))) <= members:
            raise ValueError("Reason references outside Incident")
        if not isinstance(reason.get("description"), str):
            raise ValueError("invalid Reason description")
    for did in det_members:
        det = det_index[did]
        if det.get("schema_version") != VERSION or not set(_ids(det.get("event_ids"))) <= members:
            raise ValueError("Detection references outside Incident")

    observations = {}
    for eid in sorted(members):
        event = ev_index[eid]
        if event.get("schema_version") != VERSION:
            raise ValueError("unsupported Event")
        _timestamp(event)
        raw = event.get("raw_ref")
        if not isinstance(raw, Mapping) or any(
            not isinstance(raw.get(k), str) or not raw[k].strip()
            for k in ("source_id", "record_locator")
        ):
            raise ValueError("Event lacks evidence reference")
        kind = _observation(event)
        if kind is not None:
            observations[eid] = (kind, _ip(event.get("src_ip")), _ip(event.get("dst_ip")))

    if not isinstance(provenance_records, (list, tuple)):
        raise ValueError("invalid provenance records")
    records = _index(provenance_records, "reason_id")
    groups = {}
    links = []
    occupied = set()
    if records:
        if not isinstance(verified_run, Mapping):
            raise ValueError("reviewed Run required for inferred edges")
        run_ids = set(_ids(verified_run.get("event_ids")))
        if not members <= run_ids or not run_ids <= ev_index.keys():
            raise ValueError("incomplete or mismatched reviewed Run")

    for rid, record in sorted(records.items()):
        if rid not in reason_index:
            raise ValueError("provenance Reason outside Incident")
        reason = reason_index[rid]
        verify_reason_provenance_record(record, reason, incident_id=incident_id)
        if not set(_ids(record.get("detection_ids"))) <= det_members:
            raise ValueError("provenance Detection outside Incident")
        window = record["matching_criteria"]["window_seconds"]
        matches = correlate_recon_web(events, detections, verified_run=verified_run,
                                      window_seconds=window)
        match = next((c for c in matches if c["reason_id"] == rid), None)
        if match is None:
            raise ValueError("inferred relation not regenerated")
        handoff = prepare_recon_web_handoff(
            match, events=events, detections=detections, verified_run=verified_run,
            incident_event_ids=sorted(members), incident_detection_ids=sorted(det_members),
            window_seconds=window,
        )
        if handoff["backend_reason"] != dict(reason) or build_reason_provenance_record(
            incident_id, handoff
        ) != dict(record):
            raise ValueError("inferred provenance differs from regenerated evidence")
        refs = match["event_ids"]
        flow_ids, web_id = refs[:-1], refs[-1]
        if occupied.intersection(refs):
            raise ValueError("overlapping inferred groups are unsupported")
        occupied.update(refs)
        group_key = ("group", rid)
        groups[group_key] = ("Network flow group (DET-001)", sorted(flow_ids))
        links.append((group_key, ("event", web_id), rid, sorted(refs)))

    # No node contains an IP, URL, account, raw locator or free-text label.
    # Incident-local ordinal IDs are deterministic for identical input, not
    # permanent entity IDs, cross-incident identity, or cryptographic anonymity.
    nodes = {}
    edge_specs = []
    ip_values = sorted({ip for _, src, dst in observations.values()
                        for ip in (src, dst) if ip is not None})
    for i, ip in enumerate(ip_values, 1):
        nodes[("ip", ip)] = ("ip", f"IP {i}")
    grouped_events = {eid for _, refs in groups.values() for eid in refs}
    activities = dict(groups)
    for eid, (kind, _, _) in observations.items():
        if eid not in grouped_events:
            activities[("event", eid)] = (
                "Network flow observation" if kind == "network_flow" else
                "HTTP request observation", [eid])
    for key, (label, refs) in sorted(activities.items()):
        # A group is only formed after re-running the evidence gate.
        endpoints = {(observations[eid][1], observations[eid][2]) for eid in refs}
        if len(endpoints) != 1:
            raise ValueError("inconsistent observation group endpoints")
        src, dst = next(iter(endpoints))
        nodes[key] = ("activity", label)
        if src is not None:
            edge_specs.append((("ip", src), key, "recorded_source", "observed", refs, None))
        if dst is not None:
            edge_specs.append((key, ("ip", dst), "recorded_destination", "observed", refs, None))
    for src, dst, rid, refs in links:
        edge_specs.append((src, dst, "candidate_recon_precedes_web", "inferred", refs, rid))

    # Repository requires at least one node. No supported observations =>
    # no path to save; do not invent placeholders or an empty graph.
    if not nodes:
        return None
    ids = {key: f"node_{i:04d}" for i, key in enumerate(sorted(nodes), 1)}
    output_nodes = [{"node_id": ids[key], "entity_type": nodes[key][0], "label": nodes[key][1]}
                    for key in sorted(nodes)]
    edge_specs.sort(key=lambda x: (ids[x[0]], ids[x[1]], x[2], x[3], tuple(x[4]), x[5] or ""))
    output_edges = []
    for i, (src, dst, relation, kind, refs, rid) in enumerate(edge_specs, 1):
        output_edges.append({"edge_id": f"edge_{i:04d}", "from_node": ids[src], "to_node": ids[dst],
                             "relation": relation, "evidence_kind": kind, "event_ids": list(refs),
                             "reason_id": rid})
    return {"incident_id": incident_id, "nodes": output_nodes, "edges": output_edges}
