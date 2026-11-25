"""Map correlated multi-event / chain outputs to Incident v0.1.0 contracts."""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Any

from .incident import _index, _timestamp

INCIDENT_VERSION = "0.1.0"
UTC_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z")
ALLOWED_STATUSES = frozenset({"candidate", "under_review", "closed"})
ALLOWED_SEVERITIES = frozenset({None, "informational", "low", "medium", "high", "critical"})


def to_utc_z_timestamp(value: Any) -> str:
    """Normalize a datetime or ISO-8601 string to UTC 'Z' format matching incident.schema.json."""
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("timestamp must be a non-empty string")
        if cleaned.endswith("Z"):
            if not UTC_TIMESTAMP.fullmatch(cleaned):
                raise ValueError("invalid UTC timestamp format")
            _timestamp({"timestamp": cleaned})
            return cleaned
        parsed = datetime.fromisoformat(cleaned)
        dt = parsed
    else:
        raise ValueError("unsupported timestamp type")

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)

    iso = dt.isoformat()
    if iso.endswith("+00:00"):
        return iso[:-6] + "Z"
    return iso


def _normalize_distinct_strings(items: Iterable[Any] | None, field_name: str, *, required: bool) -> list[str]:
    if items is None:
        if required:
            raise ValueError(f"{field_name} is required")
        return []
    if isinstance(items, (str, bytes)) or not isinstance(items, Iterable):
        raise ValueError(f"{field_name} must be an iterable of strings")

    result: list[str] = []
    seen: set[str] = set()
    for raw in items:
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError(f"{field_name} must contain non-empty strings")
        normalized = raw.strip()
        if normalized in seen:
            raise ValueError(f"duplicate entry in {field_name}: {normalized}")
        seen.add(normalized)
        result.append(normalized)

    if required and not result:
        raise ValueError(f"{field_name} must not be empty")
    return result


def _normalize_correlation_reasons(
    reasons: Sequence[Mapping[str, Any]] | None,
    *,
    allowed_event_ids: set[str],
) -> list[dict[str, Any]]:
    if reasons is None:
        return []
    if not isinstance(reasons, Sequence) or isinstance(reasons, (str, bytes)):
        raise ValueError("correlation_reasons must be a sequence")

    normalized_reasons: list[dict[str, Any]] = []
    seen_reason_ids: set[str] = set()
    for item in reasons:
        if not isinstance(item, Mapping):
            raise ValueError("each correlation_reason must be an object")
        reason_id = item.get("reason_id")
        description = item.get("description")
        reason_event_ids = _normalize_distinct_strings(
            item.get("event_ids"),
            "correlation_reason.event_ids",
            required=True,
        )
        if not isinstance(reason_id, str) or not reason_id.strip():
            raise ValueError("reason_id must be a non-empty string")
        if reason_id.strip() in seen_reason_ids:
            raise ValueError("duplicate reason_id")
        seen_reason_ids.add(reason_id.strip())
        if not isinstance(description, str) or not description.strip():
            raise ValueError("description must be a non-empty string")
        if not set(reason_event_ids).issubset(allowed_event_ids):
            raise ValueError("correlation_reason references event_id outside Incident event_ids")

        normalized_reasons.append(
            {
                "reason_id": reason_id.strip(),
                "description": description.strip(),
                "event_ids": reason_event_ids,
            }
        )

    normalized_reasons.sort(key=lambda r: r["reason_id"])
    return normalized_reasons


def build_incident_contract(
    *,
    events: Sequence[Mapping[str, Any]],
    title: str,
    event_ids: Sequence[str] | None = None,
    detection_ids: Sequence[str] | None = None,
    detections: Sequence[Mapping[str, Any]] | None = None,
    correlation_reasons: Sequence[Mapping[str, Any]] | None = None,
    status: str = "candidate",
    severity: str | None = None,
    confidence: float | int | None = None,
    incident_id: str | None = None,
) -> dict[str, Any]:
    """Build a strict Incident v0.1.0 dictionary conforming to schemas/incident.schema.json."""
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be a non-empty string")
    if not isinstance(status, str) or status not in ALLOWED_STATUSES:
        raise ValueError(f"unsupported status: {status}")
    if severity is not None and (not isinstance(severity, str) or severity not in ALLOWED_SEVERITIES):
        raise ValueError(f"unsupported severity: {severity}")
    if confidence is not None:
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
            raise ValueError("confidence must be a number or None")
        if not (0.0 <= float(confidence) <= 1.0):
            raise ValueError("confidence must be within [0, 1]")

    event_index = _index(events, "event_id")
    if event_ids is None:
        selected_ids = list(event_index.keys())
        if not selected_ids:
            raise ValueError("event_ids must not be empty")
    else:
        selected_ids = _normalize_distinct_strings(event_ids, "event_ids", required=True)

    try:
        selected_events = [event_index[eid] for eid in selected_ids]
    except KeyError as exc:
        raise ValueError("Incident references a missing Event") from exc

    for ev in selected_events:
        if ev.get("schema_version") != INCIDENT_VERSION:
            raise ValueError("unsupported Event schema_version")
        timestamp = ev.get("timestamp")
        if not isinstance(timestamp, str) or not UTC_TIMESTAMP.fullmatch(timestamp):
            raise ValueError("Event timestamp must match UTC ISO 8601 Z contract")
        _timestamp(ev)

    ordered_events = sorted(
        selected_events,
        key=lambda ev: (_timestamp(ev), str(ev["event_id"])),
    )
    ordered_event_ids = [str(ev["event_id"]) for ev in ordered_events]
    start_time = str(ordered_events[0]["timestamp"])
    end_time = str(ordered_events[-1]["timestamp"])
    if _timestamp(ordered_events[0]) > _timestamp(ordered_events[-1]):
        raise ValueError("start_time must be <= end_time")

    normalized_detection_ids = sorted(
        _normalize_distinct_strings(detection_ids, "detection_ids", required=False)
    )
    if detections is not None and normalized_detection_ids:
        detection_index = _index(detections, "detection_id")
        for did in normalized_detection_ids:
            det = detection_index.get(did)
            if det is None:
                raise ValueError("Incident references a missing Detection")
            if det.get("schema_version") != INCIDENT_VERSION:
                raise ValueError("unsupported Detection schema_version")
            refs = det.get("event_ids")
            if (not isinstance(refs, list) or not refs
                    or any(not isinstance(ref, str) or not ref.strip() for ref in refs)
                    or len(set(refs)) != len(refs)
                    or not set(refs).issubset(selected_ids)):
                raise ValueError("Detection references invalid or outside Incident Events")

    normalized_reasons = _normalize_correlation_reasons(
        correlation_reasons,
        allowed_event_ids=set(ordered_event_ids),
    )

    if incident_id is not None:
        if not isinstance(incident_id, str) or not incident_id.strip():
            raise ValueError("incident_id must be a non-empty string")
        resolved_id = incident_id.strip()
    else:
        reason_ids = sorted(r["reason_id"] for r in normalized_reasons)
        digest = hashlib.sha256(
            json.dumps(
                [INCIDENT_VERSION, title.strip(), sorted(ordered_event_ids), normalized_detection_ids, reason_ids],
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()
        resolved_id = "inc_" + digest

    return {
        "schema_version": INCIDENT_VERSION,
        "incident_id": resolved_id,
        "title": title.strip(),
        "status": status,
        "start_time": start_time,
        "end_time": end_time,
        "severity": severity,
        "confidence": confidence,
        "event_ids": ordered_event_ids,
        "detection_ids": normalized_detection_ids,
        "correlation_reasons": normalized_reasons,
    }


def map_chain_to_incident(
    chain: Mapping[str, Any],
    *,
    events: Sequence[Mapping[str, Any]],
    detections: Sequence[Mapping[str, Any]] | None = None,
    detection_ids: Sequence[str] | None = None,
    correlation_reasons: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Map a chain summary mapping into a strict Incident v0.1.0 candidate."""
    if not isinstance(chain, Mapping):
        raise ValueError("chain must be an object")

    raw_event_ids = chain.get("event_ids")
    if raw_event_ids is None and isinstance(chain.get("events"), Sequence):
        raw_event_ids = [
            ev.get("event_id") for ev in chain["events"] if isinstance(ev, Mapping)
        ]

    normalized_event_ids = _normalize_distinct_strings(raw_event_ids, "chain event_ids", required=True)
    chain_id = chain.get("chain_id")
    label = chain_id.strip() if isinstance(chain_id, str) and chain_id.strip() else "chain"

    if correlation_reasons is not None and (
            not isinstance(correlation_reasons, Sequence)
            or isinstance(correlation_reasons, (str, bytes))):
        raise ValueError("correlation_reasons must be a sequence")
    reasons = list(correlation_reasons) if correlation_reasons is not None else []
    if not reasons and len(normalized_event_ids) >= 2:
        reasons.append(
            {
                "reason_id": f"reason_chain_{hashlib.sha256(label.encode('utf-8')).hexdigest()[:12]}",
                "description": f"Grouped {len(normalized_event_ids)} observed events in candidate sequence ({label})",
                "event_ids": normalized_event_ids,
            }
        )

    return build_incident_contract(
        events=events,
        detections=detections,
        title=f"Review candidate: correlated event sequence ({label})",
        event_ids=normalized_event_ids,
        detection_ids=detection_ids,
        correlation_reasons=reasons,
        status="candidate",
        severity=None,
        confidence=None,
    )