"""Host -> Outbound candidate gate. No network access or causal verdict."""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import datetime
import hashlib
import json
import math
import re
from typing import Any

from .host import ServiceIdentity, detect_det003
from .outbound import ReviewedOutboundEndpoint, detect_det004
from .recon_web import _index, _validate_manifest, _utc
from .web_host import event_fingerprint

VERSION = "0.1.0"
FLOW_TIME_VERSION = "0.2.0"
RELATION = "candidate_host_precedes_outbound"
DEFAULT_WINDOW_SECONDS = 60.0
_SHA = re.compile(r"[0-9a-f]{64}")


def _reference(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def _reviewed_pairs(links, run_id, approved, events):
    if not isinstance(links, (list, tuple)):
        raise ValueError("reviewed links must be a sequence")
    fields = {"run_id", "host_event_id", "outbound_event_id", "review_ref",
              "host_event_sha256", "outbound_event_sha256",
              "process_socket_mapping_checked", "socket_flow_mapping_checked"}
    pairs = []
    seen = set()
    for link in links:
        if (not isinstance(link, Mapping) or set(link) != fields
                or link["run_id"] != run_id
                or link["process_socket_mapping_checked"] is not True
                or link["socket_flow_mapping_checked"] is not True
                or not _reference(link["review_ref"])):
            raise ValueError("invalid process-socket-flow review")
        host, flow = link["host_event_id"], link["outbound_event_id"]
        if (not _reference(host) or not _reference(flow) or host == flow
                or host not in approved or flow not in approved
                or (host, flow) in seen):
            raise ValueError("invalid or duplicate reviewed Event pair")
        seen.add((host, flow))
        for eid, field in ((host, "host_event_sha256"), (flow, "outbound_event_sha256")):
            digest = link[field]
            if (not isinstance(digest, str) or not _SHA.fullmatch(digest)
                    or digest != event_fingerprint(events[eid])):
                raise ValueError("reviewed Event snapshot differs")
        pairs.append((host, flow))
    return pairs


_FLOW_STAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:?[0-9]{2})"
)


def _flow_stamp(value):
    if not isinstance(value, str) or not _FLOW_STAMP.fullmatch(value):
        raise ValueError("invalid Suricata Flow timestamp")
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid Suricata Flow timestamp") from exc
    if stamp.utcoffset() is None:
        raise ValueError("invalid Suricata Flow timezone")
    return stamp


def _flow_interval(event):
    """Return (start, end, report), or None for legacy report-only Flow."""

    report = _utc(event.get("timestamp"))
    raw = event.get("raw_event")
    if not isinstance(raw, Mapping) or "flow" not in raw:
        return None
    flow = raw["flow"]
    if not isinstance(flow, Mapping):
        raise ValueError("invalid Suricata Flow metadata")
    if "start" not in flow and "end" not in flow:
        return None
    if raw.get("event_type") != "flow":
        raise ValueError("invalid Suricata Flow evidence type")
    if _flow_stamp(raw.get("timestamp")) != report:
        raise ValueError("Flow report timestamp differs from normalized Event")
    start, end = _flow_stamp(flow.get("start")), _flow_stamp(flow.get("end"))
    if not start <= end <= report:
        raise ValueError("invalid Suricata Flow interval")
    return start, end, report


def _outbound_time(event):
    """Use reviewed raw Flow interval where available; preserve legacy reports."""
    interval = _flow_interval(event)
    if interval is None:
        return _utc(event.get("timestamp")), None
    start, end, report = interval
    return start, (report - end).total_seconds()


def correlate_host_outbound(
    events: Sequence[Mapping[str, Any]],
    detections: Sequence[Mapping[str, Any]],
    *,
    identity: ServiceIdentity,
    endpoint: ReviewedOutboundEndpoint,
    verified_run: Mapping[str, Any] | None = None,
    reviewed_links: Sequence[Mapping[str, Any]] = (),
    window_seconds: float = DEFAULT_WINDOW_SECONDS,
) -> list[dict[str, Any]]:
    """Validate caller-reviewed process/socket/flow evidence, not derive it.

    Supply the complete relevant reviewed Run and all competing links.
    A Flow report timestamp is not necessarily connection initiation time.
    """
    if not isinstance(identity, ServiceIdentity) or not isinstance(endpoint, ReviewedOutboundEndpoint):
        raise TypeError("reviewed service identity and outbound endpoint required")
    if (type(window_seconds) not in (int, float)
            or not math.isfinite(window_seconds) or not 0 < window_seconds <= 3600):
        raise ValueError("invalid Host-Outbound window")
    ev = _index(events, "event_id")
    det = _index(detections, "detection_id")
    attested = _validate_manifest(verified_run)
    if attested is None:
        return []
    run_id, approved = attested
    if not approved <= ev.keys():
        raise ValueError("incomplete reviewed Run Events")
    pairs = _reviewed_pairs(reviewed_links, run_id, approved, ev)
    if not pairs:
        return []

    by_event = {}
    # Count all valid DET-004 observations of a logical Flow in the supplied
    # Run, even if only one of those observations has a reviewed link.
    flow_counts = Counter()
    flow_keys = {}
    for item in det.values():
        rule = item.get("rule_id")
        if rule not in ("DET-003", "DET-004"):
            continue
        refs = item.get("event_ids")
        if not isinstance(refs, list) or len(refs) != 1 or not _reference(refs[0]):
            raise ValueError("invalid stage Detection references")
        eid = refs[0]
        if eid not in approved:
            continue
        key = (rule, eid)
        if key in by_event:
            raise ValueError("duplicate stage Detection for Event")
        observed = ev[eid]
        stamp = _utc(item.get("detected_at"))
        actual = (detect_det003(observed, identity=identity, detected_at=stamp)
                  if rule == "DET-003" else
                  detect_det004(observed, endpoint=endpoint, detected_at=stamp))
        if actual is None or dict(item) != actual:
            raise ValueError("Detection differs from regenerated rule output")
        by_event[key] = item["detection_id"]

    # Re-scan approved Events rather than trust absence of a supplied
    # Detection to establish uniqueness of the Flow observation.
    for eid in approved:
        observed = ev[eid]
        if detect_det004(observed, endpoint=endpoint) is None:
            continue
        raw_id = str(observed["source_fields"]["flow_id"]).lstrip("0")
        flow_key = (observed["raw_ref"]["source_id"], raw_id)
        flow_keys[eid] = flow_key
        flow_counts[flow_key] += 1

    host_counts = Counter(host for host, _ in pairs)
    outbound_counts = Counter(flow for _, flow in pairs)
    result = []
    for host, flow in pairs:
        hid = by_event.get(("DET-003", host))
        fid = by_event.get(("DET-004", flow))
        if hid is None or fid is None:
            raise ValueError("reviewed link lacks regenerated stage Detection")
        outbound_time, report_delay = _outbound_time(ev[flow])
        gap = (outbound_time - _utc(ev[host].get("timestamp"))).total_seconds()
        if (host_counts[host] != 1 or outbound_counts[flow] != 1
                or flow_counts[flow_keys[flow]] != 1 or not 0 < gap <= window_seconds):
            continue
        version = VERSION if report_delay is None else FLOW_TIME_VERSION
        key = json.dumps([version, RELATION, run_id, hid, fid], separators=(",", ":"))
        result.append({
            "reason_id": "corr_" + hashlib.sha256(key.encode("utf-8")).hexdigest(),
            "reason_version": version,
            "relation_type": RELATION,
            "evidence_kind": "inferred",
            "event_ids": [host, flow],
            "detection_ids": [hid, fid],
            "description": (
                "검토된 단일 Run의 프로세스-소켓-Flow 연결 근거와 탐지 결과를 "
                "재검사하여 Host 이후 Outbound 관측 연관 후보를 구성함. "
                "통신 성공, 인과관계 및 정보 유출은 확정하지 않음."
                + ("" if report_delay is None else " 시간 조건에는 검토된 Flow 시작 시각을 사용함.")
            ),
            "matching_criteria": {
                "observed_gap_seconds": round(gap, 6),
                "window_seconds": window_seconds,
                "verified_run_scope": True,
                "reviewed_process_socket_link": True,
                "reviewed_socket_flow_link": True,
                "event_snapshots_matched": True,
                "unique_flow_observation": True,
                **({} if report_delay is None else {
                    "time_basis": "suricata_flow_start",
                    "flow_report_delay_seconds": round(report_delay, 6),
                }),
            },
            "limitations": [
                "External review assertions and snapshot hashes do not authenticate evidence.",
                "Flow reporting time need not be connection initiation time.",
                "The module does not independently establish process/socket ownership or causality.",
            ],
        })
    return sorted(result, key=lambda item: item["reason_id"])
