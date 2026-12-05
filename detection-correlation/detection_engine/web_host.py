"""Web -> Host review-gated correlation, not an automatic causal detector."""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
import hashlib
import json
import math
import re
from typing import Any

from .host import ServiceIdentity, detect_det003
from .recon_web import _index, _validate_manifest, _traceable, _utc, _ip
from .rules import detect_det002

VERSION = "0.1.0"
RELATION = "candidate_web_precedes_host"
DEFAULT_WINDOW_SECONDS = 60.0
_SHA = re.compile(r"[0-9a-f]{64}")


def event_fingerprint(event: Mapping[str, Any]) -> str:
    """Canonical JSON digest of a normalized snapshot, NOT source authenticity.

    Private review data must use the same serialization; never export raw
    evidence or the digest in the candidate itself.
    """
    try:
        payload = json.dumps(dict(event), sort_keys=True, ensure_ascii=False,
                             separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise ValueError("Event cannot be serialized for review") from None
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _reference(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def _reviewed_links(links, run_id, approved, events):
    if not isinstance(links, (list, tuple)):
        raise ValueError("reviewed links must be a sequence")
    seen = set()
    checked = []
    fields = {"run_id", "web_event_id", "host_event_id", "review_ref",
              "web_event_sha256", "host_event_sha256",
              "request_process_mapping_checked"}
    for link in links:
        if (not isinstance(link, Mapping) or set(link) != fields
                or link["run_id"] != run_id
                or link["request_process_mapping_checked"] is not True
                or not _reference(link["review_ref"])):
            raise ValueError("invalid request-process review")
        web, host = link["web_event_id"], link["host_event_id"]
        if (not _reference(web) or not _reference(host) or web == host
                or web not in approved or host not in approved
                or (web, host) in seen):
            raise ValueError("invalid or duplicate reviewed Event pair")
        seen.add((web, host))
        for eid, field in ((web, "web_event_sha256"), (host, "host_event_sha256")):
            digest = link[field]
            if (not isinstance(digest, str) or not _SHA.fullmatch(digest)
                    or digest != event_fingerprint(events[eid])):
                raise ValueError("reviewed Event snapshot differs")
        checked.append((web, host))
    return checked


def correlate_web_host(
    events: Sequence[Mapping[str, Any]],
    detections: Sequence[Mapping[str, Any]],
    *,
    identity: ServiceIdentity,
    verified_run: Mapping[str, Any] | None = None,
    reviewed_links: Sequence[Mapping[str, Any]] = (),
    window_seconds: float = DEFAULT_WINDOW_SECONDS,
) -> list[dict[str, Any]]:
    """Require explicit private review of request/process linkage.

    This code checks assertions and replays detectors; it cannot establish
    request-to-process lineage independently. All reviewed links and Events
    from the run must be supplied, including competing reviewed links.
    """
    if not isinstance(identity, ServiceIdentity):
        raise TypeError("reviewed service identity required")
    if (type(window_seconds) not in (int, float)
            or not math.isfinite(window_seconds) or not 0 < window_seconds <= 3600):
        raise ValueError("invalid Web-Host window")
    ev = _index(events, "event_id")
    det = _index(detections, "detection_id")
    attested = _validate_manifest(verified_run)
    if attested is None:
        return []
    run_id, approved = attested
    if not approved <= ev.keys():
        raise ValueError("incomplete reviewed Run Events")
    pairs = _reviewed_links(reviewed_links, run_id, approved, ev)
    if not pairs:
        return []

    by_event = {}
    for item in det.values():
        rule = item.get("rule_id")
        if rule not in ("DET-002", "DET-003"):
            continue
        refs = item.get("event_ids")
        if (not isinstance(refs, list) or len(refs) != 1
                or not _reference(refs[0])):
            raise ValueError("invalid stage Detection references")
        eid = refs[0]
        if eid not in approved:
            continue
        key = (rule, eid)
        if key in by_event:
            raise ValueError("duplicate stage Detection for Event")
        observed = ev[eid]
        detected_at = _utc(item.get("detected_at"))
        actual = (detect_det002(observed, detected_at=detected_at)
                  if rule == "DET-002" else
                  detect_det003(observed, identity=identity, detected_at=detected_at))
        if actual is None or dict(item) != actual:
            raise ValueError("Detection differs from regenerated rule output")
        by_event[key] = item["detection_id"]

    # Count all reviewed links before temporal filtering: a competing review
    # must not be silently removed to manufacture a unique association.
    web_counts = Counter(web for web, _ in pairs)
    host_counts = Counter(host for _, host in pairs)
    result = []
    for web, host in pairs:
        w, h = ev[web], ev[host]
        if (w.get("source_type") != "suricata" or not _traceable(w)
                or h.get("source_type") != "auditd" or not _traceable(h)):
            raise ValueError("review requires Suricata HTTP and auditd evidence")
        _ip(w.get("dst_ip"))
        wid, hid = by_event.get(("DET-002", web)), by_event.get(("DET-003", host))
        if wid is None or hid is None:
            raise ValueError("reviewed link lacks regenerated stage Detection")
        delta = (_utc(h.get("timestamp")) - _utc(w.get("timestamp"))).total_seconds()
        if web_counts[web] != 1 or host_counts[host] != 1:
            continue
        # Strict observed order; same timestamp is insufficient.
        if not 0 < delta <= window_seconds:
            continue
        key = json.dumps([VERSION, RELATION, run_id, wid, hid], separators=(",", ":"))
        result.append({
            "reason_id": "corr_" + hashlib.sha256(key.encode("utf-8")).hexdigest(),
            "reason_version": VERSION,
            "relation_type": RELATION,
            "evidence_kind": "inferred",
            "event_ids": [web, host],
            "detection_ids": [wid, hid],
            "description": (
                "검토된 단일 Run의 요청-프로세스 연결 근거와 탐지 결과를 "
                "재검사하여 Web 이후 Host 관측 연관 후보를 구성함. "
                "공격 인과관계와 침해 성공은 확정하지 않음."
            ),
            "matching_criteria": {
                "observed_gap_seconds": round(delta, 6),
                "window_seconds": window_seconds,
                "verified_run_scope": True,
                "reviewed_request_process_link": True,
                "event_snapshots_matched": True,
            },
            "limitations": [
                "External review assertions and snapshot hashes do not authenticate evidence.",
                "The module does not independently establish request-to-process lineage.",
                "Observed ordering is not proof of attack causality.",
            ],
        })
    return sorted(result, key=lambda item: item["reason_id"])
