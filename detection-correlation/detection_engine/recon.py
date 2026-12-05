"""DET-001: tentative TCP port fan-out detection over Suricata Common Events.

Only normalized Suricata network/flow records count. The result is a
review-worthy observation, *not* proof of a malicious scanner, a verified
run association, or a multi-stage Incident.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import ipaddress
import json
import math
from pathlib import Path
import sys
from typing import Any

from .correlation import _load_jsonl
from .rules import _utc_timestamp

RULE_ID = "DET-001"
RULE_VERSION = "0.1.0"
DEFAULT_MIN_PORTS = 4
DEFAULT_WINDOW_SECONDS = 60.0


def _event_time(value: object) -> datetime:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("Event timestamp must be UTC ISO 8601 Z")
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid Event timestamp") from exc
    if stamp.utcoffset() is None or stamp.utcoffset().total_seconds() != 0:
        raise ValueError("Event timestamp must be UTC")
    return stamp


def _ip(value: object) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        return None


def _flow_record(event: dict[str, Any]) -> tuple | None:
    """Return grouping data or None; never derive absent network facts."""
    if (event.get("schema_version") != "0.1.0"
            or event.get("source_type") != "suricata"
            or event.get("event_category") != "network"
            or event.get("event_action") != "flow"):
        return None
    fields = event.get("source_fields")
    ref = event.get("raw_ref")
    if not isinstance(fields, dict) or not isinstance(ref, dict):
        return None
    if fields.get("proto") != "TCP":
        return None
    flow_id = fields.get("flow_id")
    if (isinstance(flow_id, bool) or not isinstance(flow_id, (str, int))
            or not str(flow_id).strip()):
        return None
    source_id = ref.get("source_id")
    if not isinstance(source_id, str) or not source_id.strip():
        return None
    locator = ref.get("record_locator")
    if not isinstance(locator, str) or not locator.strip():
        return None
    src = _ip(event.get("src_ip"))
    dst = _ip(event.get("dst_ip"))
    port = event.get("dst_port")
    if (src is None or dst is None or src == dst
            or isinstance(port, bool) or not isinstance(port, int)
            or not 1 <= port <= 65535):
        return None
    return (source_id, src, dst, port, str(flow_id), _event_time(event.get("timestamp")))


def _detection(events: list[tuple[datetime, str, int]], min_ports: int) -> dict[str, Any]:
    event_ids = [event_id for _, event_id, _ in events]
    key = json.dumps([RULE_ID, RULE_VERSION, sorted(event_ids)], separators=(",", ":"))
    detection_id = "det_" + hashlib.sha256(key.encode("utf-8")).hexdigest()
    elapsed = round((events[-1][0] - events[0][0]).total_seconds(), 6)
    return {
        "schema_version": "0.1.0",
        "detection_id": detection_id,
        "rule_id": RULE_ID,
        "rule_version": RULE_VERSION,
        "detected_at": _utc_timestamp(None),
        "detection_type": "network_recon",
        "severity": "low",
        "confidence": None,
        "reason": (
            f"같은 정규화 로그 수집 범위에서 동일한 출발지/목적지 간 TCP Flow가 "
            f"짧은 시간에 서로 다른 목적지 포트 {min_ports}개 이상에 기록됨. "
            "정찰 가능성을 검토할 후보이며 악성 의도나 스캔 성공은 확정하지 않음."
        ),
        "event_ids": event_ids,
        "matched_fields": {
            "indicator": "distinct_tcp_destination_port_fanout",
            "unique_dst_port_count": len(events),
            "observed_span_seconds": elapsed,
        },
        "assessment": "suspicious_activity",
    }


def _eligible_starts(records, min_ports, window_seconds):
    """Necessary cardinality bound, not a replacement for greedy selection.

    For each sorted start, maintain the exact original inclusive window.
    A successful greedy result must use distinct ports AND flow IDs, so
    either cardinality below the threshold makes success impossible.
    A positive bound does not prove a valid greedy result.
    """
    size = len(records)
    eligible = bytearray(size)
    if (size < min_ports
            or len({row[2] for row in records}) < min_ports
            or len({row[3] for row in records}) < min_ports):
        return eligible
    ports, flows = Counter(), Counter()
    end = 0
    for start, (first, _, port, flow_id) in enumerate(records):
        while (end < size
               and (records[end][0] - first).total_seconds() <= window_seconds):
            ports[records[end][2]] += 1
            flows[records[end][3]] += 1
            end += 1
        eligible[start] = len(ports) >= min_ports and len(flows) >= min_ports
        # Every start is in its own positive-duration window.
        ports[port] -= 1
        flows[flow_id] -= 1
        if not ports[port]:
            del ports[port]
        if not flows[flow_id]:
            del flows[flow_id]
    return eligible


def detect_det001(
    events: list[dict[str, Any]],
    *,
    min_ports: int = DEFAULT_MIN_PORTS,
    window_seconds: float = DEFAULT_WINDOW_SECONDS,
    detected_at: datetime | None = None,
) -> list[dict[str, Any]]:
    """Detect minimal non-overlapping fan-out windows per source_id/src/dst.

    source_id is a collection *partition*, not independent Run ground truth.
    Each distinct TCP flow_id and destination port counts at most once.
    """
    if isinstance(min_ports, bool) or not isinstance(min_ports, int) or not 2 <= min_ports <= 100:
        raise ValueError("min_ports must be an integer between 2 and 100")
    if (isinstance(window_seconds, bool)
            or not isinstance(window_seconds, (int, float))
            or not math.isfinite(window_seconds) or not 0 < window_seconds <= 600):
        raise ValueError("window_seconds must be between 0 and 600 seconds")
    if not isinstance(events, list):
        raise TypeError("events must be a list")
    effective_detected_at = _utc_timestamp(detected_at)
    groups: dict[tuple[str, str, str], list[tuple[datetime, str, int, str]]] = defaultdict(list)
    used_ids: set[str] = set()

    for event in events:
        if not isinstance(event, dict):
            raise ValueError("each Event must be an object")
        event_id = event.get("event_id")
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("Event must have a valid event_id")
        if event_id in used_ids:
            raise ValueError("duplicate event_id")
        used_ids.add(event_id)
        parsed = _flow_record(event)
        if parsed is None:
            continue
        source_id, src, dst, port, flow_id, time = parsed
        groups[(source_id, src, dst)].append((time, event_id, port, flow_id))

    output: list[dict[str, Any]] = []
    for key in sorted(groups):
        records = sorted(groups[key], key=lambda item: (item[0], item[1]))
        # The eager bound penalizes quickly successful positive workloads.
        # Start with the exact legacy greedy search and construct the bound
        # at most once, only after a failed start that has enough remaining
        # records to justify another attempt.
        eligible = None
        bound_offset = 0
        start = 0
        while len(records) - start >= min_ports:
            if eligible is not None and not eligible[start - bound_offset]:
                start += 1
                continue
            first = records[start][0]
            selected: list[tuple[datetime, str, int]] = []
            ports: set[int] = set()
            flows: set[str] = set()
            last_used: int | None = None
            for index in range(start, len(records)):
                stamp, event_id, port, flow_id = records[index]
                if (stamp - first).total_seconds() > window_seconds:
                    break
                if port in ports or flow_id in flows:
                    continue
                ports.add(port)
                flows.add(flow_id)
                selected.append((stamp, event_id, port))
                if len(ports) >= min_ports:
                    last_used = index
                    break
            if last_used is None:
                start += 1
                if eligible is None and len(records) - start >= min_ports:
                    bound_offset = start
                    eligible = _eligible_starts(records[start:], min_ports, window_seconds)
                continue
            result = _detection(selected, min_ports)
            result["detected_at"] = effective_detected_at
            # Do not expose actual src/dst IP or destination ports in output.
            result["matched_fields"]["unique_dst_port_count"] = len(ports)
            result["matched_fields"]["time_window_seconds"] = window_seconds
            output.append(result)
            start = last_used + 1

    return sorted(output, key=lambda item: item["detection_id"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="DET-001 Suricata TCP fan-out candidate detection")
    parser.add_argument("--input", type=Path, required=True, help="Normalized Common Event JSONL")
    parser.add_argument("--min-ports", type=int, default=DEFAULT_MIN_PORTS)
    parser.add_argument("--window-seconds", type=float, default=DEFAULT_WINDOW_SECONDS)
    args = parser.parse_args(argv)
    try:
        for result in detect_det001(_load_jsonl(args.input),
                                   min_ports=args.min_ports, window_seconds=args.window_seconds):
            print(json.dumps(result, ensure_ascii=False))
        return 0
    except (OSError, ValueError, TypeError) as exc:
        print("DET-001 failed: " + type(exc).__name__, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
