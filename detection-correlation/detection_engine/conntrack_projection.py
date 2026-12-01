"""Bounded IPv4 CT_NEW classification and TCP projection.

Excluded records are not verified flows or NAT evidence. Common structure is
checked, but protocol-specific semantics and unconsumed nested attributes
remain outside this contract. No socket or persistence.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import struct

from .conntrack_decode import (
    MAX_PAYLOAD, ConntrackRecord, _attributes, _field, decode_ipv4_tcp_record,
)
from .conntrack_transport import MAX_BYTES, MAX_RECORDS

TCP = 6
UDP = 17
ICMP = 1
# CTA_PROTO_* scalar widths from Linux nfnetlink_conntrack.h.
_PROTO_WIDTHS = {1: 1, 2: 2, 3: 2, 4: 2, 5: 1, 6: 1, 7: 2, 8: 1, 9: 1}


@dataclass(frozen=True)
class ProtocolExclusion:
    payload_index: int
    protocol: int
    reason: str = "unsupported_protocol"


@dataclass(frozen=True)
class TcpProjection:
    payload_count: int
    records: tuple[ConntrackRecord, ...] = field(repr=False)
    tcp_payload_indices: tuple[int, ...]
    exclusions: tuple[ProtocolExclusion, ...]

    @property
    def record_count(self):
        return len(self.records)

    @property
    def excluded_count(self):
        return len(self.exclusions)


def _tuple_protocol(data):
    fields = _attributes(data, {1, 2, 3})
    if 3 in fields:
        raise ValueError("Directional conntrack zone unsupported")
    ips = _attributes(_field(fields, 1), {1, 2, 3, 4})
    if 3 in ips or 4 in ips:
        raise ValueError("IPv4 tuple required")
    _field(ips, 1, 4)
    _field(ips, 2, 4)
    proto = _attributes(_field(fields, 2), set(_PROTO_WIDTHS))
    number = _field(proto, 1, 1)[0]
    if number == 0:
        raise ValueError("Reserved protocol number")
    for kind, size in _PROTO_WIDTHS.items():
        if kind in proto:
            _field(proto, kind, size)
    if number in (TCP, UDP):
        _field(proto, 2, 2)
        _field(proto, 3, 2)
        if any(kind in proto for kind in range(4, 10)):
            raise ValueError("Conflicting protocol attributes")
    elif number == ICMP:
        for kind in (4, 5, 6):
            _field(proto, kind, _PROTO_WIDTHS[kind])
        if any(kind in proto for kind in (2, 3, 7, 8, 9)):
            raise ValueError("Conflicting protocol attributes")
    elif (2 in proto) != (3 in proto):
        raise ValueError("Incomplete port pair")
    return number


def classify_ipv4_protocol(payload):
    """Identify matching original/reply protocol after common structural checks.

    Unknown fields stay opaque. UDP ports are checked for width, not service
    validity; excluded non-TCP records are never promoted to mapping evidence.
    This is not a complete protocol-specific decoder or authenticity check.
    """
    if not isinstance(payload, bytes) or not 4 < len(payload) <= MAX_PAYLOAD:
        raise ValueError("Bounded bytes payload required")
    if payload[:2] != b"\x02\x00":
        raise ValueError("IPv4 nfgenmsg version 0 required")
    fields = _attributes(payload[4:], {1, 2, 3, 18})
    original = _tuple_protocol(_field(fields, 1))
    reply = _tuple_protocol(_field(fields, 2))
    if original != reply:
        raise ValueError("Original and reply protocol disagree")
    _field(fields, 3, 4)
    if 18 in fields:
        _field(fields, 18, 2)
    return original


def project_ipv4_tcp_payloads(payloads):
    """Project bounded immutable raw payloads without dropping their positions.

    Every index is either decoded as TCP or explicitly excluded. A malformed
    record in the checked structure rejects the entire projection. No partial
    result, deduplication or NAT/lifetime inference for excluded records.
    """
    if type(payloads) is not tuple or len(payloads) > MAX_RECORDS:
        raise ValueError("Bounded immutable payload collection required")
    total = 0
    records, indices, exclusions = [], [], []
    for index, data in enumerate(payloads):
        protocol = classify_ipv4_protocol(data)
        total += len(data)
        if total > MAX_BYTES:
            raise ValueError("Projection byte limit exceeded")
        if protocol == TCP:
            records.append(decode_ipv4_tcp_record(data))
            indices.append(index)
        else:
            exclusions.append(ProtocolExclusion(index, protocol))
    return TcpProjection(len(payloads), tuple(records), tuple(indices),
                         tuple(exclusions))
