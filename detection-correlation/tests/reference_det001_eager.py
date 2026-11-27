"""Frozen #153 eager cardinality-bound DET-001 for paired testing only.
Shared parser, bound and ID helpers are unchanged by the lazy scheduling patch.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import datetime
import math
from typing import Any
from detection_engine.recon import DEFAULT_MIN_PORTS, DEFAULT_WINDOW_SECONDS, _flow_record, _detection, _eligible_starts
from detection_engine.rules import _utc_timestamp

def eager_detect_det001(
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
        eligible = _eligible_starts(records, min_ports, window_seconds)
        start = 0
        while start < len(records):
            if not eligible[start]:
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
                continue
            result = _detection(selected, min_ports)
            result["detected_at"] = effective_detected_at
            # Do not expose actual src/dst IP or destination ports in output.
            result["matched_fields"]["unique_dst_port_count"] = len(ports)
            result["matched_fields"]["time_window_seconds"] = window_seconds
            output.append(result)
            start = last_used + 1

    return sorted(output, key=lambda item: item["detection_id"])
