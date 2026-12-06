"""Bounded, explicit IPv4 ctnetlink dump transport.

No socket is opened on import. Caller owns a fresh, bound, unsubscribed
NETLINK_NETFILTER socket in the approved namespace. Only CT_GET is sent.
Raw payloads are private; no printing, persistence, retry or evidence synthesis.
"""
from __future__ import annotations

import math
import socket
import struct
import time

CT_GET = 0x101
CT_NEW = 0x100
NLMSG_ERROR = 2
NLMSG_DONE = 3
NLMSG_OVERRUN = 4
NLM_F_MULTI = 2
NLM_F_DUMP_INTR = 0x10
REQUEST_DUMP = 0x301
MAX_DATAGRAM = 65536
MAX_RECORDS = 4096
MAX_BYTES = 8 * 1024 * 1024
MAX_DATAGRAMS = 8192
MAX_SECONDS = 10.0


class DumpError(ValueError):
    """Incomplete, unsupported or invalid dump; no partial output."""


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def _messages(data):
    if not isinstance(data, bytes) or not data:
        raise DumpError("Empty or invalid datagram")
    offset = 0
    while offset < len(data):
        if len(data) - offset < 16:
            raise DumpError("Truncated message header")
        length, kind, flags, seq, portid = struct.unpack_from("=IHHII", data, offset)
        aligned = (length + 3) & ~3
        if length < 16 or aligned > len(data) - offset:
            raise DumpError("Invalid message length or alignment")
        yield kind, flags, seq, portid, data[offset + 16:offset + length]
        offset += aligned


def read_ipv4_dump(sock, *, sequence=1, timeout=5.0,
                   max_records=MAX_RECORDS, max_bytes=MAX_BYTES,
                   max_datagrams=MAX_DATAGRAMS, clock=time.monotonic):
    """Return immutable raw CT_NEW payloads only after clean NLMSG_DONE.

    This deliberately retains all IPv4 protocol payloads; transport does not
    silently discard unsupported protocols. An empty successful dump is valid.
    The caller must close the socket after each call (including errors).
    This snapshot cannot establish lifetime, completeness of sensor capture,
    namespace identity, socket ownership, or absence of concurrent mutations.
    """
    if (not _integer(sequence, 1, 0xffffffff)
            or type(timeout) not in (int, float)
            or not math.isfinite(timeout) or not 0 < timeout <= MAX_SECONDS
            or not _integer(max_records, 1, MAX_RECORDS)
            or not _integer(max_bytes, 1, MAX_BYTES)
            or not _integer(max_datagrams, 1, MAX_DATAGRAMS)):
        raise DumpError("Invalid dump limits")
    if (sock.family != socket.AF_NETLINK or sock.type != socket.SOCK_RAW
            or sock.proto != 12):
        raise DumpError("NETLINK_NETFILTER raw socket required")
    address = sock.getsockname()
    if (not isinstance(address, tuple) or len(address) != 2
            or not _integer(address[0], 1, 0xffffffff) or address[1] != 0):
        raise DumpError("Fresh bound unicast socket required")
    portid = address[0]
    body = struct.pack("!BBH", socket.AF_INET, 0, 0)
    request = struct.pack("=IHHII", 16 + len(body), CT_GET, REQUEST_DUMP,
                          sequence, portid) + body
    deadline = clock() + timeout
    records = []
    total_bytes = 0
    try:
        sock.settimeout(timeout)
        if sock.sendto(request, (0, 0)) != len(request):
            raise DumpError("Incomplete request")
        for _ in range(max_datagrams):
            remaining = deadline - clock()
            if remaining <= 0:
                raise DumpError("Dump deadline exceeded")
            sock.settimeout(remaining)
            data, _, recv_flags, sender = sock.recvmsg(MAX_DATAGRAM)
            if clock() >= deadline:
                raise DumpError("Dump deadline exceeded")
            if sender != (0, 0):
                raise DumpError("Unexpected Netlink sender")
            if recv_flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC):
                raise DumpError("Truncated response")
            if not isinstance(data, bytes) or len(data) > MAX_DATAGRAM:
                raise DumpError("Invalid datagram size")
            total_bytes += len(data)
            if total_bytes > max_bytes:
                raise DumpError("Dump byte limit exceeded")
            done = False
            for kind, flags, seq, destination, payload in _messages(data):
                if done:
                    raise DumpError("Message after dump completion")
                if seq != sequence or destination != portid:
                    raise DumpError("Unexpected reply identity")
                if flags & NLM_F_DUMP_INTR:
                    raise DumpError("Interrupted dump")
                if kind == NLMSG_OVERRUN:
                    raise DumpError("Netlink overrun")
                if kind == NLMSG_ERROR:
                    # No ACK requested. Even an unsolicited success ACK is
                    # rejected in this deliberately narrow dump contract.
                    raise DumpError("Netlink error or unexpected ACK")
                if kind == NLMSG_DONE:
                    if (not flags & NLM_F_MULTI or len(payload) != 4
                            or struct.unpack("=i", payload)[0] != 0):
                        raise DumpError("Invalid or failed dump completion")
                    done = True
                    continue
                if kind != CT_NEW or not flags & NLM_F_MULTI:
                    raise DumpError("Unexpected dump message")
                if len(payload) <= 4 or payload[:2] != b"\x02\x00":
                    raise DumpError("Invalid IPv4 nfgenmsg")
                if len(records) >= max_records:
                    raise DumpError("Dump record limit exceeded")
                records.append(payload)
            if done:
                return tuple(records)
    except OSError as exc:
        # Do not leak raw endpoints or kernel diagnostic payloads.
        raise DumpError("Netlink I/O failed or timed out") from exc
    raise DumpError("Dump datagram limit exceeded")
