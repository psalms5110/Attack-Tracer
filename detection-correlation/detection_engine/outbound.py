"""DET-004 preview: reviewed outbound endpoint observation.

A configured sensor partition and exact endpoint tuple are required.
No default destinations, IP-geography inference, network access or C2 verdict.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
import hashlib
import ipaddress
import json
from typing import Any

from .identity_text import valid_identity_text as _text
from .recon import _event_time
from .rules import _utc_timestamp

RULE_ID = "DET-004"
RULE_VERSION = "0.1.0"


_MAX_FLOW_ID = 2**64 - 1
_MAX_FLOW_ID_TEXT = str(_MAX_FLOW_ID)


def _valid_flow_id(value):
    """Accept positive uint64 IDs, including existing decimal string forms."""
    if type(value) is int:
        return 0 < value <= _MAX_FLOW_ID
    if not isinstance(value, str) or not value.isascii() or not value.isdecimal():
        return False
    digits = value.lstrip("0")
    # Compare canonical decimal digits without converting unbounded strings.
    return bool(digits) and (len(digits) < len(_MAX_FLOW_ID_TEXT)
                             or (len(digits) == len(_MAX_FLOW_ID_TEXT)
                                 and digits <= _MAX_FLOW_ID_TEXT))


def _address(value):
    if not _text(value) or "%" in value:
        return None
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return None
    # Do not silently map IPv4-mapped IPv6 or non-unicast endpoints.
    if (address.is_unspecified or address.is_multicast or address.is_loopback
            or address.is_link_local
            or getattr(address, "ipv4_mapped", None) is not None
            or str(address) == "255.255.255.255"):
        return None
    return address


def _port(value):
    return type(value) is int and 1 <= value <= 65535


@dataclass(frozen=True)
class ReviewedOutboundEndpoint:
    """Explicit, externally reviewed source partition and endpoint tuple.

    'External' describes the reviewed Lab boundary, not IP public/private
    status. Caller must establish orientation, routing/NAT and ownership.
    """
    source_id: str
    internal_ip: str
    external_ip: str
    protocol: str
    destination_port: int

    def __post_init__(self):
        src, dst = _address(self.internal_ip), _address(self.external_ip)
        if (not _text(self.source_id) or src is None or dst is None
                or src == dst or src.version != dst.version
                or self.protocol not in ("TCP", "UDP")
                or not _port(self.destination_port)):
            raise ValueError("invalid reviewed outbound endpoint")
        object.__setattr__(self, "internal_ip", str(src))
        object.__setattr__(self, "external_ip", str(dst))


def detect_det004(
    event: Mapping[str, Any], *,
    endpoint: ReviewedOutboundEndpoint,
    detected_at: datetime | None = None,
) -> dict[str, Any] | None:
    """Return a low-severity review candidate, not proof of connection success.

    Only normalized Suricata Flow observations are considered. HTTP records,
    absent fields and unrelated endpoints never become inferred Flow evidence.
    """
    if not isinstance(endpoint, ReviewedOutboundEndpoint):
        raise TypeError("explicit reviewed outbound endpoint required")
    if not isinstance(event, Mapping):
        raise TypeError("event must be a mapping")
    if event.get("schema_version") != "0.1.0":
        raise ValueError("expected Common Event schema_version 0.1.0")
    if (event.get("source_type"), event.get("event_category"),
            event.get("event_action")) != ("suricata", "network", "flow"):
        return None
    ref, fields = event.get("raw_ref"), event.get("source_fields")
    if not isinstance(ref, Mapping) or not isinstance(fields, Mapping):
        return None
    if ref.get("source_id") != endpoint.source_id or not _text(ref.get("record_locator")):
        return None
    flow_id = fields.get("flow_id")
    if not _valid_flow_id(flow_id):
        return None
    src, dst = _address(event.get("src_ip")), _address(event.get("dst_ip"))
    if (src is None or dst is None
            or str(src) != endpoint.internal_ip or str(dst) != endpoint.external_ip
            or fields.get("proto") != endpoint.protocol
            or not _port(event.get("src_port"))
            or not _port(event.get("dst_port"))
            or event["dst_port"] != endpoint.destination_port):
        return None

    event_id = event.get("event_id")
    if not _text(event_id):
        raise ValueError("matching event must have a valid event_id")
    _event_time(event.get("timestamp"))
    key = json.dumps([RULE_ID, RULE_VERSION, event_id], ensure_ascii=False,
                     separators=(",", ":")).encode("utf-8")
    return {
        "schema_version": "0.1.0",
        "detection_id": "det_" + hashlib.sha256(key).hexdigest(),
        "rule_id": RULE_ID,
        "rule_version": RULE_VERSION,
        "detected_at": _utc_timestamp(detected_at),
        "detection_type": "suspicious_outbound_activity",
        "severity": "low",
        "confidence": None,
        "reason": (
            "검토된 수집 구획에서 내부 출발지와 외부 관심 목적지의 "
            "프로토콜 및 목적지 포트가 일치하는 Flow를 관측함. "
            "연결 성공, 악성 통신 또는 정보 유출을 확정하지 않음."
        ),
        "event_ids": [event_id],
        "matched_fields": {
            "indicator": "reviewed_outbound_endpoint_observed",
            "reviewed_endpoint_matched": True,
        },
        "assessment": "suspicious_activity",
    }
