"""Bounded, offline IPv4/TCP ctnetlink record decoder.

Input is one CT_NEW message payload (nfgenmsg followed by attributes), not
an entire Netlink datagram. No socket, subprocess, namespace change, evidence
generation or persistence. A snapshot is not a NAT lifetime or ownership proof.
"""
from __future__ import annotations

from dataclasses import dataclass
import ipaddress
import struct

MAX_PAYLOAD = 65536
IPS_SRC_NAT = 1 << 4
IPS_DST_NAT = 1 << 5


@dataclass(frozen=True)
class TcpTuple:
    src_ip: str
    src_port: int
    dst_ip: str
    dst_port: int

    def reverse(self):
        return TcpTuple(self.dst_ip, self.dst_port, self.src_ip, self.src_port)


@dataclass(frozen=True)
class ConntrackRecord:
    original: TcpTuple
    reply: TcpTuple
    status: int
    zone: int | None

    @property
    def translated(self):
        return self.reply.reverse()

    @property
    def mapping_type(self):
        source = (self.original.src_ip, self.original.src_port) != (
            self.translated.src_ip, self.translated.src_port)
        destination = (self.original.dst_ip, self.original.dst_port) != (
            self.translated.dst_ip, self.translated.dst_port)
        if (source != bool(self.status & IPS_SRC_NAT)
                or destination != bool(self.status & IPS_DST_NAT)):
            raise ValueError("NAT status and tuple disagree")
        if source and destination:
            return "combined_nat"
        if source:
            return "source_nat"
        if destination:
            return "destination_nat"
        return "direct"


def _attributes(data, known):
    """Only retain relevant attrs; reject duplicate known attrs and bad framing."""
    result = {}
    offset = 0
    while offset < len(data):
        if len(data) - offset < 4:
            raise ValueError("Truncated attribute header")
        length, kind = struct.unpack_from("=HH", data, offset)
        aligned = (length + 3) & ~3
        if length < 4 or aligned > len(data) - offset:
            raise ValueError("Invalid attribute length or alignment")
        kind &= 0x3fff
        if kind in known:
            if kind in result:
                raise ValueError("Duplicate relevant attribute")
            result[kind] = data[offset + 4:offset + length]
        offset += aligned
    return result


def _field(fields, key, size=None):
    value = fields.get(key)
    if value is None or (size is not None and len(value) != size):
        raise ValueError("Missing or invalid attribute")
    return value


def _decode_tuple(data):
    fields = _attributes(data, {1, 2, 3})
    # Direction-specific zones require separate semantics; never collapse them.
    if 3 in fields:
        raise ValueError("Directional conntrack zone unsupported")
    ips = _attributes(_field(fields, 1), {1, 2, 3, 4})
    proto = _attributes(_field(fields, 2), {1, 2, 3})
    if 3 in ips or 4 in ips or _field(proto, 1, 1) != b"\x06":
        raise ValueError("Only IPv4 TCP supported")
    source = str(ipaddress.IPv4Address(_field(ips, 1, 4)))
    destination = str(ipaddress.IPv4Address(_field(ips, 2, 4)))
    sport = struct.unpack("!H", _field(proto, 2, 2))[0]
    dport = struct.unpack("!H", _field(proto, 3, 2))[0]
    if not sport or not dport:
        raise ValueError("Positive TCP ports required")
    return TcpTuple(source, sport, destination, dport)


def decode_ipv4_tcp_record(payload):
    """Decode a single bounded CT_NEW payload; reject unsupported/ambiguous data.

    Top-level CTA_ZONE absence remains None (not an asserted zone 0).
    Loopback is allowed for bounded experiments, not for socket_flow_mapping.
    No timestamp, lifetime, Run identity, witness ref or review is inferred.
    """
    if not isinstance(payload, bytes) or not 4 < len(payload) <= MAX_PAYLOAD:
        raise ValueError("Bounded bytes payload required")
    family, version, _ = struct.unpack_from("!BBH", payload)
    if family != 2 or version != 0:
        raise ValueError("IPv4 nfgenmsg version 0 required")
    fields = _attributes(payload[4:], {1, 2, 3, 18})
    original = _decode_tuple(_field(fields, 1))
    reply = _decode_tuple(_field(fields, 2))
    status = struct.unpack("!I", _field(fields, 3, 4))[0]
    zone = struct.unpack("!H", _field(fields, 18, 2))[0] if 18 in fields else None
    record = ConntrackRecord(original, reply, status, zone)
    # Check direction and status agreement before returning any record.
    _ = record.mapping_type
    return record
