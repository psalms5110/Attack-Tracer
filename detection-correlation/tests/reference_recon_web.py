"""Frozen #152 Recon-Web candidate enumeration; test only.
Shares unchanged input validation and detector replay helpers.
"""
from __future__ import annotations
from collections import Counter
from collections.abc import Mapping, Sequence
import hashlib
import json
import math
from typing import Any
from detection_engine.recon_web import VERSION, RELATION, DEFAULT_WINDOW_SECONDS, _index, _validate_manifest, _recon, _web

def reference_correlate_recon_web(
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

    matches = []
    for rid, r in recon:
        if r is None:
            continue
        r_ids, r_end, r_src, r_dst = r
        if not set(r_ids).issubset(approved_ids):
            continue
        for wid, w in web:
            if w is None:
                continue
            w_event, w_time, w_src, w_dst = w
            if w_event not in approved_ids or r_src != w_src or r_dst != w_dst:
                continue
            delta = (w_time - r_end).total_seconds()
            if 0 <= delta <= window_seconds:
                matches.append((rid, wid, r_ids, w_event, round(delta, 6)))

    count_r = Counter(rid for rid, *_ in matches)
    count_w = Counter(wid for _, wid, *_ in matches)
    result = []
    for rid, wid, r_ids, w_event, delta in matches:
        if count_r[rid] != 1 or count_w[wid] != 1:
            continue  # fail closed on ambiguous one-to-many matching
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
