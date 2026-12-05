"""Full Scenario B Attack Path projection over a regenerated producer preview.

The existing Recon-Web projection is preserved. New inferred edges require
the full reviewed inputs, not merely persisted Reason descriptions or hashes.
No database write, automatic compromise verdict, or invented process/socket.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .attack_path import build_attack_path
from .scenario_b import verify_scenario_b_preview

WEB_HOST = "candidate_web_precedes_host"
HOST_OUTBOUND = "candidate_host_precedes_outbound"


def _one_activity(path, event_id):
    """Locate the exact network activity using observed Event references."""
    node_types = {n["node_id"]: n["entity_type"] for n in path["nodes"]}
    matches = set()
    for edge in path["edges"]:
        if edge["evidence_kind"] != "observed" or edge["event_ids"] != [event_id]:
            continue
        if edge["relation"] == "recorded_source":
            matches.add(edge["to_node"])
        elif edge["relation"] == "recorded_destination":
            matches.add(edge["from_node"])
    if len(matches) != 1:
        raise ValueError("missing or ambiguous observed network activity")
    node = next(iter(matches))
    if node_types.get(node) != "activity":
        raise ValueError("expected observed activity node")
    return node


def build_scenario_b_attack_path(
    preview: Mapping[str, Any], **inputs: Any,
) -> dict[str, Any]:
    """Return the existing Attack Path payload for a fully verified preview.

    Inputs are the same as reconstruct_scenario_b(). Incomplete, stale or
    modified producer previews are rejected rather than rendered as a full
    chain. Use the original builder for a partial/observed-only network path.
    """
    verify_scenario_b_preview(preview, **inputs)
    incident = preview["incident"]
    members = set(incident["event_ids"])
    detection_members = set(incident["detection_ids"])
    # The reconstruction accepts repository-wide inputs. Scope the old
    # builder to the same Run so unrelated records cannot influence replay.
    run_ids = set(inputs["verified_run"]["event_ids"])
    scoped_events = [e for e in inputs["events"] if e["event_id"] in run_ids]
    scoped_detections = [
        d for d in inputs["detections"]
        if d.get("rule_id") in ("DET-001", "DET-002", "DET-003", "DET-004")
        and set(d["event_ids"]) <= run_ids
    ]
    path = build_attack_path(
        incident, events=scoped_events, detections=scoped_detections,
        provenance_records=[preview["unpersisted_recon_provenance_record"]],
        verified_run=inputs["verified_run"],
    )
    if path is None:
        raise ValueError("full candidate has no supported network path")
    stages = {r["candidate"]["relation_type"]: r["candidate"]
              for r in preview["unpersisted_stage_records"]}
    if set(stages) != {WEB_HOST, HOST_OUTBOUND}:
        raise ValueError("unexpected stage preview records")
    wh, ho = stages[WEB_HOST], stages[HOST_OUTBOUND]
    web_id, host_id = wh["event_ids"]
    shared_host, outbound_id = ho["event_ids"]
    if host_id != shared_host:
        raise ValueError("Host anchor differs")
    web_node = _one_activity(path, web_id)
    outbound_node = _one_activity(path, outbound_id)
    if web_node == outbound_node:
        raise ValueError("Web and Outbound activity nodes overlap")

    # Host identity is an observed normalized field already checked by
    # DET-003 replay. Do not expose its value or invent a socket/process ID.
    host_event = next(e for e in scoped_events if e["event_id"] == host_id)
    if not host_event.get("host") or not host_event.get("process"):
        raise ValueError("missing normalized Host execution observation")
    nodes, edges = path["nodes"], path["edges"]
    for node in nodes:
        if node["node_id"] == outbound_node:
            node["label"] = "Outbound flow observation (DET-004)"
    host_node = f"node_{len(nodes) + 1:04d}"
    host_activity = f"node_{len(nodes) + 2:04d}"
    nodes.extend([
        {"node_id": host_node, "entity_type": "host", "label": "Host 1"},
        {"node_id": host_activity, "entity_type": "activity",
         "label": "Host process execution observation (DET-003)"},
    ])
    reasons = {r["reason_id"]: r for r in incident["correlation_reasons"]}

    def append_edge(src, dst, relation, kind, refs, rid=None):
        if not refs or len(refs) != len(set(refs)) or not set(refs) <= members:
            raise ValueError("edge Events outside Incident")
        if kind == "inferred":
            if rid not in reasons or set(refs) != set(reasons[rid]["event_ids"]):
                raise ValueError("edge differs from Reason membership")
        elif rid is not None:
            raise ValueError("observed edge cannot carry inferred Reason")
        edges.append({
            "edge_id": f"edge_{len(edges) + 1:04d}",
            "from_node": src, "to_node": dst, "relation": relation,
            "evidence_kind": kind, "event_ids": sorted(refs), "reason_id": rid,
        })

    append_edge(host_node, host_activity, "recorded_host_execution",
                "observed", [host_id])
    for src, dst, candidate in ((web_node, host_activity, wh),
                                (host_activity, outbound_node, ho)):
        if not set(candidate["detection_ids"]) <= detection_members:
            raise ValueError("stage Detection outside Incident")
        append_edge(src, dst, candidate["relation_type"], "inferred",
                    candidate["event_ids"], candidate["reason_id"])

    # There is deliberately no observed Host -> IP or process -> socket
    # edge. Only the actual network record and reviewed inferred association
    # are projected. Check all final edges, including reused Recon-Web ones.
    node_ids = {node["node_id"] for node in nodes}
    if len(node_ids) != len(nodes) or len({e["edge_id"] for e in edges}) != len(edges):
        raise ValueError("duplicate graph identities")
    for edge in edges:
        if (edge["from_node"] not in node_ids or edge["to_node"] not in node_ids
                or not set(edge["event_ids"]) <= members):
            raise ValueError("invalid final graph references")
        if edge["evidence_kind"] == "inferred" and (
                edge["reason_id"] not in reasons
                or set(edge["event_ids"]) != set(reasons[edge["reason_id"]]["event_ids"])):
            raise ValueError("inferred edge lacks exact Reason evidence")
    return path
