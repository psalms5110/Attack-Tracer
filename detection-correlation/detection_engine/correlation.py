"""MVP: explainable, conservative cross-source HTTP observation matching.

This is an *observation-pair candidate*, not incident reconstruction and not
proof of two independent attack attempts. It consumes Detection Result v0.1.0
and Common Event v0.1.0 JSONL. No network or DB dependency.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Mapping
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any

from .identity_text import valid_identity_text

RULE_ID = "DET-002"
REASON_VERSION = "0.1.0"
DEFAULT_WINDOW_SECONDS = 3.0


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    result = []
    with path.open("r", encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path.name}:{line_no}: invalid JSON") from exc
            if not isinstance(obj, dict):
                raise ValueError(f"{path.name}:{line_no}: expected object")
            result.append(obj)
    return result


def _event_index(events: list[dict[str, Any]], source: str) -> dict[str, dict[str, Any]]:
    index = {}
    for event in events:
        if not isinstance(event, Mapping):
            raise ValueError(f"{source}: expected Event object")
        event_id = event.get("event_id")
        if not valid_identity_text(event_id):
            raise ValueError(f"{source}: invalid event_id")
        if event.get("source_type") != source:
            raise ValueError(f"{source}: unexpected source_type")
        if event_id in index:
            raise ValueError(f"{source}: duplicate event_id")
        index[event_id] = event
    return index


def _detected_events(detections: list[dict[str, Any]], index: dict[str, dict[str, Any]]):
    """Only DET-002 results referencing exactly one existing event are eligible."""
    selected = []
    seen_event_ids = set()
    seen_detection_ids = set()
    for det in detections:
        if not isinstance(det, Mapping):
            raise ValueError("expected Detection object")
        if det.get("rule_id") != RULE_ID:
            continue
        ids = det.get("event_ids")
        det_id = det.get("detection_id")
        if (
            not isinstance(ids, list)
            or len(ids) != 1
            or not valid_identity_text(ids[0])
            or ids[0] not in index
        ):
            raise ValueError("DET-002 must reference exactly one existing Event")
        if not valid_identity_text(det_id):
            raise ValueError("DET-002 has invalid detection_id")
        if ids[0] in seen_event_ids:
            raise ValueError("duplicate DET-002 for the same Event")
        if det_id in seen_detection_ids:
            raise ValueError("duplicate DET-002 detection_id")
        seen_event_ids.add(ids[0])
        seen_detection_ids.add(det_id)
        selected.append((index[ids[0]], det))
    return selected


def _utc_timestamp(event: dict[str, Any]) -> datetime:
    value = event.get("timestamp")
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("Event timestamp must be UTC ISO 8601 Z")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid Event timestamp") from exc
    if dt.tzinfo is None:
        raise ValueError("timestamp lacks timezone")
    return dt


def _eligible_http(event: dict[str, Any]) -> bool:
    h = event.get("http")
    return (
        event.get("event_category") == "web"
        and event.get("event_action") == "http_request"
        and isinstance(h, dict)
        and isinstance(h.get("method"), str)
        and bool(h["method"])
        and isinstance(h.get("url_path"), str)
        and bool(h["url_path"])
        and isinstance(h.get("status_code"), int)
        and not isinstance(h["status_code"], bool)
        and isinstance(event.get("src_ip"), str)
        and bool(event["src_ip"])
    )


def _delta_if_match(left: dict[str, Any], right: dict[str, Any], window: float) -> float | None:
    if not (_eligible_http(left) and _eligible_http(right)):
        return None
    keys = ("method", "url_path", "status_code")
    if any(left["http"][k] != right["http"][k] for k in keys):
        return None
    if left["src_ip"] != right["src_ip"]:
        return None
    delta = abs((_utc_timestamp(left) - _utc_timestamp(right)).total_seconds())
    return delta if delta <= window else None


def correlate_det002(
    nginx_events: list[dict[str, Any]],
    suricata_events: list[dict[str, Any]],
    nginx_detections: list[dict[str, Any]],
    suricata_detections: list[dict[str, Any]],
    *,
    window_seconds: float = DEFAULT_WINDOW_SECONDS,
) -> list[dict[str, Any]]:
    """Return only unambiguous 1:1 cross-source candidate matches.

    Ambiguous matches are not guessed; duplicate event identifiers are errors.
    The source IP match on sanitized samples is only a consistency check and
    must NOT be taken as independent proof of client identity.
    """
    if (
        isinstance(window_seconds, bool)
        or not isinstance(window_seconds, (int, float))
        or not 0 <= window_seconds <= 10
        or not math.isfinite(window_seconds)
    ):
        raise ValueError("window_seconds must be a finite number between 0 and 10")
    nginx_index = _event_index(nginx_events, "nginx")
    suricata_index = _event_index(suricata_events, "suricata")
    if nginx_index.keys() & suricata_index.keys():
        raise ValueError("duplicate event_id across sources")
    nginx = _detected_events(nginx_detections, nginx_index)
    suricata = _detected_events(suricata_detections, suricata_index)
    if ({det["detection_id"] for _, det in nginx}
            & {det["detection_id"] for _, det in suricata}):
        raise ValueError("duplicate DET-002 detection_id across sources")
    candidates = []
    for i, (n_event, _) in enumerate(nginx):
        for j, (s_event, _) in enumerate(suricata):
            delta = _delta_if_match(n_event, s_event, window_seconds)
            if delta is not None:
                candidates.append((i, j, delta))
    count_n = Counter(i for i, _, _ in candidates)
    count_s = Counter(j for _, j, _ in candidates)

    output = []
    for i, j, delta in candidates:
        if count_n[i] != 1 or count_s[j] != 1:
            continue  # refuse ambiguous pairing without inventing a relationship
        n_event, n_det = nginx[i]
        s_event, s_det = suricata[j]
        ids = [n_event["event_id"], s_event["event_id"]]
        digest = hashlib.sha256(json.dumps(
            [REASON_VERSION, RULE_ID, *sorted(ids)], separators=(",", ":")
        ).encode("utf-8")).hexdigest()
        output.append({
            "reason_id": "corr_" + digest,
            "reason_version": REASON_VERSION,
            "event_ids": ids,
            "detection_ids": [n_det["detection_id"], s_det["detection_id"]],
            "evidence_kind": "inferred",
            "relation_type": "candidate_same_http_request",
            "description": (
                "Nginx 및 Suricata에서 관측한 DET-002 이벤트의 시각, "
                "HTTP 메서드, 요청 경로, 응답 상태 및 출발지 IP가 일치함. "
                "동일 요청의 복수 관측으로 추정되며 공격 성공이나 Incident 확정은 아님."
            ),
            "matching_criteria": {
                "timestamp_delta_seconds": round(delta, 6),
                "window_seconds": window_seconds,
                "http_method_equal": True,
                "http_url_equal": True,
                "http_status_equal": True,
                "src_ip_equal": True,
            },
            "limitations": [
                "This is an inferred candidate, not independently proven causality.",
                "Anonymized IP equality alone does not prove matching origin.",
                "No host or outbound evidence is verified by this pairing.",
            ],
        })
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Match DET-002 cross-source observation pairs")
    for name in ("events-nginx", "events-suricata", "detections-nginx", "detections-suricata"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--window-seconds", type=float, default=DEFAULT_WINDOW_SECONDS)
    args = parser.parse_args(argv)
    try:
        outputs = correlate_det002(
            _load_jsonl(args.events_nginx),
            _load_jsonl(args.events_suricata),
            _load_jsonl(args.detections_nginx),
            _load_jsonl(args.detections_suricata),
            window_seconds=args.window_seconds,
        )
        for item in outputs:
            print(json.dumps(item, ensure_ascii=False))
        return 0
    except (OSError, ValueError) as exc:
        # Keep raw logs / original URLs / IPs out of error diagnostics.
        print(f"Correlation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
