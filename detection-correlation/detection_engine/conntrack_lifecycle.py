"""Offline replay of a narrow IPv4 conntrack notification stream.

No subscription, socket, clock sampling, DB writes or lifetime inference.
Receive metadata is supplied by the caller, not authenticated by this module.
A matched NEW/DESTROY pair is a diagnostic observation, never NAT validity.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import struct

from .conntrack_acquisition import AcquisitionScope
from .conntrack_decode import ConntrackRecord, _attributes, _field, decode_ipv4_tcp_record
from .conntrack_projection import classify_ipv4_protocol
from .conntrack_transport import (
    CT_NEW, DumpError, MAX_BYTES, MAX_DATAGRAM, MAX_DATAGRAMS, MAX_RECORDS,
    _messages,
)

CT_DELETE = 0x102
NEW, UPDATE, DESTROY = 1, 2, 3
CTA_ID = 12
MAX_WINDOW_NS = 60_000_000_000
_UINT64_MAX = (1 << 64) - 1


class LifecycleError(ValueError):
    """No usable replay result."""


@dataclass(frozen=True)
class EventDatagram:
    scope: AcquisitionScope = field(repr=False)
    group: int  # NETLINK_PKTINFO group number, not sockaddr_nl bitmask
    sender_port: int
    receive_flags: int  # only zero accepted in this narrow contract
    received_ns: int  # receiver monotonic observation, not kernel event time
    data: bytes = field(repr=False)


@dataclass(frozen=True)
class EventObservation:
    datagram_index: int
    message_index: int
    group: int
    received_ns: int
    protocol: int
    conntrack_id: int = field(repr=False)
    record: ConntrackRecord | None = field(repr=False)


@dataclass(frozen=True)
class ObservedPair:
    new_index: int
    destroy_index: int
    update_indices: tuple[int, ...]


@dataclass(frozen=True)
class LifecycleReplay:
    scope: AcquisitionScope = field(repr=False)
    capture_start_ns: int
    capture_end_ns: int
    datagrams: tuple[EventDatagram, ...] = field(repr=False)
    observations: tuple[EventObservation, ...] = field(repr=False)
    paired: tuple[ObservedPair, ...]
    open_new_indices: tuple[int, ...]
    left_censored_indices: tuple[int, ...]
    excluded_indices: tuple[int, ...]
    capture_sha256: str
    # A caller report of no detected loss is not a completeness proof.
    capture_completeness_verified: bool = field(default=False, init=False)
    nat_validity_verified: bool = field(default=False, init=False)


def _uint(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def _decode_datagram(frame, index):
    if (not isinstance(frame, EventDatagram)
            or type(frame.group) is not int or frame.group not in (NEW, UPDATE, DESTROY)
            or not _uint(frame.sender_port, 0)
            or not _uint(frame.receive_flags, 0)
            or not isinstance(frame.data, bytes)
            or not 0 < len(frame.data) <= MAX_DATAGRAM):
        raise LifecycleError("Unsupported notification envelope")
    try:
        for message_index, (kind, flags, seq, port, data) in enumerate(_messages(frame.data)):
            expected_kind = CT_DELETE if frame.group == DESTROY else CT_NEW
            expected_flags = 0x600 if frame.group == NEW else 0
            # Deliberately narrow unsolicited kernel broadcast subset.
            # Do not apply dump sequence/destination semantics to notifications.
            # A kernel-originated DESTROY multicast can carry the deleting
            # requester's port ID in nlmsg_pid. This is not the actual
            # sender address, which must still be kernel port zero above.
            # Do not interpret the header port as authenticated attribution.
            if (kind != expected_kind or flags != expected_flags
                    or seq != 0 or (frame.group != DESTROY and port != 0)):
                raise LifecycleError("Unsupported notification header")
            protocol = classify_ipv4_protocol(data)
            attrs = _attributes(data[4:], {CTA_ID})
            ident = struct.unpack("!I", _field(attrs, CTA_ID, 4))[0]
            record = decode_ipv4_tcp_record(data) if protocol == 6 else None
            yield EventObservation(index, message_index, frame.group,
                                   frame.received_ns, protocol, ident, record)
    except (DumpError, ValueError) as exc:
        raise LifecycleError("Invalid or unsupported notification") from exc


def _identity(record):
    return (record.zone, record.original, record.reply)


def _directions(record):
    # Conservative across zones: absent zone is not asserted to be zero.
    # Overlapping directional tuples in different zones are also blocked.
    return {record.original, record.reply}


def replay_ipv4_notifications(datagrams, *, expected_scope: AcquisitionScope,
                              capture_start_ns: int, capture_end_ns: int,
                              loss_state: str):
    """Replay one bounded, explicitly scoped, caller-supplied capture window.

    loss_state must be 'none_reported'; 'unknown'/'reported' (and any other
    value) reject the entire result. This is an input assertion, not proof
    of lossless capture. No dump seeding or generation across windows.
    Indices reference ordered observations, not packet or event timestamps.
    Unknown-start TCP observations stay left-censored, even on DESTROY.
    """
    if (not isinstance(expected_scope, AcquisitionScope)
            or type(datagrams) is not tuple or len(datagrams) > MAX_DATAGRAMS
            or not _uint(capture_start_ns, _UINT64_MAX)
            or not _uint(capture_end_ns, _UINT64_MAX)
            or not 0 < capture_end_ns - capture_start_ns <= MAX_WINDOW_NS):
        raise LifecycleError("Invalid bounded capture")
    if loss_state != "none_reported":
        raise LifecycleError("Capture loss reported or unknown")

    digest = hashlib.sha256(b"capstone:ct-notifications:v1\0")
    digest.update(struct.pack("!QQ", capture_start_ns, capture_end_ns))
    total, previous = 0, capture_start_ns
    observations = []
    for di, frame in enumerate(datagrams):
        if (not isinstance(frame, EventDatagram) or frame.scope != expected_scope
                or not _uint(frame.received_ns, _UINT64_MAX)
                or not previous <= frame.received_ns <= capture_end_ns
                or not isinstance(frame.data, bytes)):
            raise LifecycleError("Capture scope or receive order mismatch")
        total += len(frame.data)
        if total > MAX_BYTES:
            raise LifecycleError("Capture byte limit exceeded")
        for row in _decode_datagram(frame, di):
            if len(observations) >= MAX_RECORDS:
                raise LifecycleError("Capture observation limit exceeded")
            observations.append(row)
        # Hash includes group, receive time and exact datagram, not scope
        # authentication or external capture provenance.
        digest.update(struct.pack("!IQI", frame.group, frame.received_ns, len(frame.data)))
        digest.update(frame.data)
        previous = frame.received_ns

    active = {}  # ID -> (record, NEW index or None, update indices)
    retired = set()
    directions = {}  # directional tuple -> active ID; no cross-zone guessing
    paired, left, excluded = [], [], []
    for i, row in enumerate(observations):
        record = row.record
        if record is None:
            excluded.append(i)
            continue
        ident = row.conntrack_id
        state = active.get(ident)
        if ident in retired:
            raise LifecycleError("Retired TCP ID reused or late event")
        if state is not None:
            prior, first, updates = state
            if row.group == NEW or _identity(prior) != _identity(record):
                raise LifecycleError("Duplicate NEW or TCP identity conflict")
        else:
            if any(d in directions for d in _directions(record)):
                raise LifecycleError("Competing directional tuple")
            first = i if row.group == NEW else None
            updates = []
            if row.group != DESTROY:
                for d in _directions(record):
                    directions[d] = ident
                active[ident] = (record, first, updates)
        if first is None:
            left.append(i)
        if row.group == UPDATE:
            updates.append(i)
        elif row.group == DESTROY:
            if state is not None:
                for d in _directions(record):
                    del directions[d]
                del active[ident]
            retired.add(ident)
            if first is not None:
                paired.append(ObservedPair(first, i, tuple(updates)))

    open_new = tuple(sorted(first for _, first, _ in active.values() if first is not None))
    return LifecycleReplay(expected_scope, capture_start_ns, capture_end_ns,
                           datagrams, tuple(observations), tuple(paired), open_new,
                           tuple(left), tuple(excluded), digest.hexdigest())
