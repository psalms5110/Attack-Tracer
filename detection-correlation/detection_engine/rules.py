"""Small, evidence-limited rules over normalized Common Event records.

DET-002 v0.1.0 is a DVWA SQLi-lab heuristic, not a generic SQL injection
classifier. A quote in the URL is an indication to review, not proof that
SQL injection succeeded or even that the input was malicious.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime, timezone
import hashlib
import json
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from .identity_text import valid_identity_text

RULE_ID = "DET-002"
RULE_VERSION = "0.1.0"
SQLI_LAB_PATH = "/vulnerabilities/sqli/"


def _detection_id(event_id: str) -> str:
    """One deterministic detection identity per (rule, version, Event ID)."""
    payload = json.dumps(
        [RULE_ID, RULE_VERSION, event_id],
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return "det_" + hashlib.sha256(payload).hexdigest()


def _utc_timestamp(value: datetime | None) -> str:
    if value is None:
        value = datetime.now(timezone.utc)
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("detected_at must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds").replace(
        "+00:00", "Z"
    )


def detect_det002(
    event: Mapping[str, Any], *, detected_at: datetime | None = None
) -> dict[str, Any] | None:
    """Flag a quote in the DVWA SQLi ``id`` query parameter.

    Input: Common Event v0.1.0 (not raw Nginx/Suricata lines).
    Returns a Detection Result v0.1.0 or None.
    The original URL/query value is intentionally never echoed into
    matched_fields because it might contain sensitive data.
    """
    if not isinstance(event, Mapping):
        raise TypeError("event must be a mapping")
    if event.get("schema_version") != "0.1.0":
        raise ValueError("expected Common Event schema_version 0.1.0")
    source_type = event.get("source_type")
    if not isinstance(source_type, str) or source_type not in {"nginx", "suricata"}:
        return None
    if event.get("event_category") != "web" or event.get("event_action") != "http_request":
        return None

    http = event.get("http")
    if not isinstance(http, Mapping) or http.get("method") != "GET":
        return None
    url_path = http.get("url_path")
    if not isinstance(url_path, str):
        return None

    # urlsplit strips ASCII tabs/newlines (and, on newer Python versions,
    # leading C0 controls/spaces). Do not match a rewritten request target.
    # Percent-encoded characters remain data for the existing single decode.
    if any(ord(char) <= 32 or ord(char) == 127 for char in url_path):
        return None

    # Match only the explicitly authorized DVWA exercise route.
    try:
        parts = urlsplit(url_path)
        if parts.path != SQLI_LAB_PATH:
            return None
        # parse_qsl decodes ordinary percent-encoded URL parameters once.
        suspicious = any(
            key == "id" and "'" in value
            for key, value in parse_qsl(parts.query, keep_blank_values=True)
        )
    except ValueError:
        return None
    if not suspicious:
        return None

    event_id = event.get("event_id")
    if not valid_identity_text(event_id):
        raise ValueError("matching event must have a valid event_id")

    return {
        "schema_version": "0.1.0",
        "detection_id": _detection_id(event_id),
        "rule_id": RULE_ID,
        "rule_version": RULE_VERSION,
        "detected_at": _utc_timestamp(detected_at),
        "detection_type": "web_attack_attempt",
        "severity": "low",
        "confidence": None,
        "reason": (
            "DVWA SQLi 실습 경로의 id 쿼리 값에서 작은따옴표를 관측함. "
            "입력 검토가 필요하며 공격 또는 침해 성공을 의미하지 않음."
        ),
        "event_ids": [event_id],
        "matched_fields": {
            "http.url_path": SQLI_LAB_PATH,
            "http.query_parameter": "id",
            "indicator": "single_quote",
        },
        "assessment": "suspicious_activity",
    }


def detect_events(
    events: Iterable[Mapping[str, Any]], *, detected_at: datetime | None = None
) -> list[dict[str, Any]]:
    """Apply the current MVP rule to a sequence of normalized Events.

    Duplicate Event IDs are not silently discarded. Persistence or the calling
    pipeline must define its own duplicate-input handling policy.
    """
    detections = []
    for event in events:
        result = detect_det002(event, detected_at=detected_at)
        if result is not None:
            detections.append(result)
    return detections
