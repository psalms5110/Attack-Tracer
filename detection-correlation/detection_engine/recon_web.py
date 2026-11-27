"""Conservative, evidence-gated DET-001 -> DET-002 correlation candidate.

This module never creates an Incident, and it never treats two independent
experiments as one attack. A verified run manifest is an externally audited
input, not something this code can prove merely by reading flags.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import defaultdict
from collections.abc import Mapping, Sequence
from datetime import datetime
import hashlib
import ipaddress
import json
import math
from typing import Any

from .recon import detect_det001
from .rules import detect_det002

VERSION = "0.1.0"
RELATION = "candidate_recon_precedes_web"
DEFAULT_WINDOW_SECONDS = 1800.0


def _utc(value: object) -> datetime:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("timestamp must be UTC ISO 8601 Z")
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid UTC timestamp") from exc
    if stamp.utcoffset() is None or stamp.utcoffset().total_seconds() != 0:
        raise ValueError("timestamp must be UTC")
    return stamp


def _index(items: Sequence[Mapping[str, Any]], key: str) -> dict[str, Mapping[str, Any]]:
    result: dict[str, Mapping[str, Any]] = {}
    for item in items:
        if not isinstance(item, Mapping):
            raise ValueError("input records must be objects")
        value = item.get(key)
        if not isinstance(value, str) or not value.strip() or value in result:
            raise ValueError(f"missing or duplicate {key}")
        result[value] = item
    return result


def _ids(value: object, label: str, *, minimum: int) -> list[str]:
    if (not isinstance(value, list) or len(value) < minimum
            or any(not isinstance(v, str) or not v.strip() for v in value)
            or len(set(value)) != len(value)):
        raise ValueError(f"invalid {label}")
    return value


def _ip(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("missing IP address")
    try:
        return str(ipaddress.ip_address(value))
    except ValueError as exc:
        raise ValueError("invalid IP address") from exc


def _validate_manifest(manifest: Mapping[str, Any] | None) -> tuple[str, frozenset[str]] | None:
    """Require a named, externally reviewed run/evidence attestation.

    Flags and references are claims from the Lab reviewer, not cryptographic
    verification. The caller must verify the referenced private manifest.
    """
    if manifest is None:
        return None
    if not isinstance(manifest, Mapping) or set(manifest) != {
        "schema_version", "run_id", "verification_ref", "event_ids",
        "identity_mapping_checked", "clock_alignment_checked",
    }:
        raise ValueError("invalid verified-run manifest fields")
    if manifest["schema_version"] != VERSION:
        raise ValueError("unsupported manifest version")
    for field in ("run_id", "verification_ref"):
        value = manifest[field]
        if not isinstance(value, str) or not value.strip() or "\n" in value:
            raise ValueError("invalid manifest reference")
    if manifest["identity_mapping_checked"] is not True or manifest["clock_alignment_checked"] is not True:
        raise ValueError("unverified identity mapping or clock alignment")
    return manifest["run_id"], frozenset(_ids(manifest["event_ids"], "manifest.event_ids", minimum=2))


def _traceable(event: Mapping[str, Any]) -> bool:
    raw_ref = event.get("raw_ref")
    return (isinstance(raw_ref, Mapping)
            and all(isinstance(raw_ref.get(key), str) and raw_ref[key].strip()
                    for key in ("source_id", "record_locator")))


def _recon(det: Mapping[str, Any], event_index: Mapping[str, Mapping[str, Any]]) -> tuple[list[str], datetime, str, str] | None:
    if det.get("rule_id") != "DET-001":
        return None
    if (det.get("schema_version") != VERSION or det.get("rule_version") != VERSION
            or det.get("detection_type") != "network_recon"
            or det.get("assessment") != "suspicious_activity"):
        raise ValueError("unsupported DET-001 result")
    refs = _ids(det.get("event_ids"), "DET-001.event_ids", minimum=4)
    try:
        events = [event_index[eid] for eid in refs]
    except KeyError as exc:
        raise ValueError("DET-001 references missing Event") from exc
    flow_ids, ports, scopes, endpoints, stamps = set(), set(), set(), set(), []
    for event in events:
        fields = event.get("source_fields")
        if (event.get("schema_version") != VERSION or event.get("source_type") != "suricata"
                or event.get("event_category") != "network" or event.get("event_action") != "flow"
                or not isinstance(fields, Mapping) or fields.get("proto") != "TCP"
                or not _traceable(event)):
            raise ValueError("DET-001 requires traceable Suricata TCP Flow events")
        flow_id = fields.get("flow_id")
        port = event.get("dst_port")
        if (isinstance(flow_id, bool) or not isinstance(flow_id, (str, int))
                or not str(flow_id).strip() or isinstance(port, bool)
                or not isinstance(port, int) or not 1 <= port <= 65535):
            raise ValueError("invalid flow identity or port")
        flow_ids.add(str(flow_id))
        ports.add(port)
        scopes.add(event["raw_ref"]["source_id"])
        endpoints.add((_ip(event.get("src_ip")), _ip(event.get("dst_ip"))))
        stamps.append(_utc(event.get("timestamp")))
    criteria = det.get("matched_fields")
    if not isinstance(criteria, Mapping):
        raise ValueError("DET-001 matching fields missing")
    window = criteria.get("time_window_seconds")
    if (isinstance(window, bool) or not isinstance(window, (int, float))
            or not math.isfinite(window) or not 0 < window <= 600):
        raise ValueError("invalid DET-001 observation window")
    if (len(flow_ids) != len(refs) or len(ports) != len(refs) or len(scopes) != 1
            or len(endpoints) != 1 or len(refs) < 4 or
            (max(stamps) - min(stamps)).total_seconds() > window or
            criteria.get("unique_dst_port_count") != len(ports)):
        raise ValueError("DET-001 supporting Flow evidence is inconsistent")
    # Rerun the actual detector: matching metadata is insufficient to prove
    # that a DET-001 result came from the committed rule implementation.
    regenerated = detect_det001(
        [dict(event) for event in events],
        min_ports=len(refs),
        window_seconds=window,
    )
    if (len(regenerated) != 1
            or regenerated[0]["detection_id"] != det.get("detection_id")
            or regenerated[0]["matched_fields"] != dict(criteria)
            or regenerated[0]["event_ids"] != refs
            or det.get("severity") != regenerated[0]["severity"]
            or det.get("confidence") is not None):
        raise ValueError("DET-001 does not match regenerated detector result")
    src, dst = next(iter(endpoints))
    return refs, max(stamps), src, dst


def _web(det: Mapping[str, Any], event_index: Mapping[str, Mapping[str, Any]]) -> tuple[str, datetime, str, str] | None:
    if det.get("rule_id") != "DET-002":
        return None
    if (det.get("schema_version") != VERSION or det.get("rule_version") != VERSION
            or det.get("detection_type") != "web_attack_attempt"
            or det.get("assessment") != "suspicious_activity"):
        raise ValueError("unsupported DET-002 result")
    refs = _ids(det.get("event_ids"), "DET-002.event_ids", minimum=1)
    if len(refs) != 1:
        raise ValueError("DET-002 must reference one Event")
    event = event_index.get(refs[0])
    if event is None:
        raise ValueError("DET-002 references missing Event")
    # The real DET-002 engine emits both Nginx and Suricata results.
    # Nginx has no reliable destination IP in Common Event v0.1.0, so skip
    # its valid detection rather than aborting the entire correlation batch.
    if event.get("source_type") == "nginx":
        return None
    http = event.get("http")
    if (event.get("schema_version") != VERSION or event.get("source_type") != "suricata"
            or event.get("event_category") != "web" or event.get("event_action") != "http_request"
            or not _traceable(event) or not isinstance(http, Mapping)
            or http.get("method") != "GET" or not isinstance(http.get("url_path"), str)
            or not http["url_path"]):
        raise ValueError("DET-002 requires traceable Suricata HTTP Event")
    regenerated = detect_det002(event)
    if (regenerated is None
            or regenerated["detection_id"] != det.get("detection_id")
            or regenerated["matched_fields"] != det.get("matched_fields")
            or regenerated["severity"] != det.get("severity")
            or det.get("confidence") is not None):
        raise ValueError("DET-002 does not match regenerated detector result")
    return refs[0], _utc(event.get("timestamp")), _ip(event.get("src_ip")), _ip(event.get("dst_ip"))


def correlate_recon_web(
    events: Sequence[Mapping[str, Any]],
    detections: Sequence[Mapping[str, Any]],
    *,
    verified_run: Mapping[str, Any] | None = None,
    window_seconds: float = DEFAULT_WINDOW_SECONDS,
) -> list[dict[str, Any]]:
    """Produce unambiguous *inferred* precursor candidates, never Incidents.

    A missing verified-run manifest intentionally yields no connections.
    """
    if (isinstance(window_seconds, bool) or not isinstance(window_seconds, (int, float))
            or not math.isfinite(window_seconds) or not 0 < window_seconds <= 3600):
        raise ValueError("invalid cross-stage observation window")
    indexed_events = _index(events, "event_id")
    indexed_detections = _index(detections, "detection_id")
    attested = _validate_manifest(verified_run)
    if attested is None:
        return []
    run_id, approved_ids = attested
    recon = []
    web = []
    for det in indexed_detections.values():
        if det.get("rule_id") not in {"DET-001", "DET-002"}:
            continue
        refs = det.get("event_ids")
        # Only inspected and attested Events are eligible for this run.
        # A repository query may contain detections from unrelated runs.
        if not isinstance(refs, list) or any(not isinstance(v, str) for v in refs):
            raise ValueError("invalid detection Event references")
        if not set(refs).issubset(approved_ids):
            continue
        if det.get("rule_id") == "DET-001":
            recon.append((det["detection_id"], _recon(det, indexed_events)))
        else:
            w = _web(det, indexed_events)
            if w is not None:
                web.append((det["detection_id"], w))

    # Partition only after all original validation/replay has completed.
    # Eligibility depends on canonical directed endpoints, not source_id.
    web_groups = defaultdict(list)
    for wid, w in web:
        if w is not None and w[0] in approved_ids:
            w_event, w_time, w_src, w_dst = w
            web_groups[(w_src, w_dst)].append((w_time, wid, w_event))
    recon_groups = defaultdict(list)
    for rid, r in recon:
        if r is not None and set(r[0]).issubset(approved_ids):
            r_ids, r_end, r_src, r_dst = r
            recon_groups[(r_src, r_dst)].append((rid, r_ids, r_end))

    result = []
    for key, group in recon_groups.items():
        ordered = sorted(web_groups.get(key, ()))
        if not ordered:
            continue
        times = [row[0] for row in ordered]
        # Each recon has an inclusive contiguous interval of eligible web
        # times. Accumulate web degrees by range additions, not pair lists.
        differences = [0] * (len(ordered) + 1)
        singletons = []
        for rid, r_ids, r_end in group:
            lo = bisect_left(times, r_end)
            # Compare the same float total_seconds() as the legacy loop.
            # Avoid timedelta rounding/overflow when building an end time.
            hi = bisect_right(times, window_seconds, lo=lo,
                              key=lambda stamp: (stamp - r_end).total_seconds())
            if hi == lo:
                continue
            differences[lo] += 1
            differences[hi] -= 1
            if hi - lo == 1:
                singletons.append((lo, rid, r_ids, r_end))
        degree = 0
        unique_web = bytearray(len(ordered))
        for i in range(len(ordered)):
            degree += differences[i]
            unique_web[i] = degree == 1
        for i, rid, r_ids, r_end in singletons:
            if not unique_web[i]:
                continue
            w_time, wid, w_event = ordered[i]
            delta = round((w_time - r_end).total_seconds(), 6)
            reason_key = json.dumps([VERSION, RELATION, run_id, rid, wid], separators=(",", ":"))
            result.append({
                "reason_id": "corr_" + hashlib.sha256(reason_key.encode("utf-8")).hexdigest(),
                "reason_version": VERSION,
                "relation_type": RELATION,
                "evidence_kind": "inferred",
                "event_ids": [*r_ids, w_event],
                "detection_ids": [rid, wid],
                "description": "검증된 단일 실행 범위에서 동일 출발지/목적지의 TCP 포트 다중 관측 후 Web 의심 요청이 관측됨. 연관 후보일 뿐 인과관계나 공격 성공은 미확정.",
                "matching_criteria": {
                    "observed_gap_seconds": delta,
                    "window_seconds": window_seconds,
                    "verified_run_scope": True,
                    "network_endpoints_equal": True,
                },
                "limitations": [
                    "The verified-run manifest is an external review assertion, not cryptographic proof.",
                    "Suricata flow timestamps may reflect reporting time, not scan start.",
                    "Observed ordering and network endpoints do not prove attack causality.",
                ],
            })
    return sorted(result, key=lambda item: item["reason_id"])
