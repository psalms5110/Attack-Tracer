"""One bounded IPv4 snapshot in the caller's approved Linux namespace.

No import-time I/O, setns, privilege escalation, retries, printing or storage.
Scope equality is a consistency check, not an authorization mechanism.
A snapshot is not operation-time ownership, an atomic table or NAT lifetime.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import socket
import struct
import sys
import time
import uuid

from .conntrack_decode import ConntrackRecord, decode_ipv4_tcp_record
from .conntrack_transport import DumpError, read_ipv4_dump
from .conntrack_projection import TcpProjection, project_ipv4_tcp_payloads

MAX_CLOCK_SAMPLE_NS = 10_000_000
MAX_CLOCK_SPREAD_NS = 100_000_000


class AcquisitionError(ValueError):
    """No usable snapshot returned."""


@dataclass(frozen=True)
class NamespaceIdentity:
    device: int
    inode: int


@dataclass(frozen=True, repr=False)
class AcquisitionScope:
    boot_id: str
    network: NamespaceIdentity
    clock: NamespaceIdentity


@dataclass(frozen=True)
class ClockSample:
    monotonic_before_ns: int
    realtime_ns: int
    monotonic_after_ns: int

    @property
    def offset_bounds(self):
        return (self.realtime_ns - self.monotonic_after_ns,
                self.realtime_ns - self.monotonic_before_ns)


@dataclass(frozen=True)
class ConntrackSnapshot:
    scope: AcquisitionScope = field(repr=False)
    started: ClockSample
    finished: ClockSample
    raw_payloads: tuple[bytes, ...] = field(repr=False)
    records: tuple[ConntrackRecord, ...] = field(repr=False)
    payload_sha256: str

    @property
    def record_count(self):
        return len(self.records)


def _namespace(name):
    info = os.stat("/proc/thread-self/ns/" + name)
    if info.st_ino <= 0 or info.st_dev < 0:
        raise AcquisitionError("Invalid namespace identity")
    return NamespaceIdentity(info.st_dev, info.st_ino)


def read_scope():
    """Read current thread scope. Caller must approve it independently."""
    if sys.platform != "linux":
        raise AcquisitionError("Linux required")
    try:
        with Path("/proc/sys/kernel/random/boot_id").open("rb") as stream:
            raw = stream.read(129)
        if len(raw) > 128:
            raise ValueError("Oversized boot identity")
        boot = raw.decode("ascii").strip()
        if str(uuid.UUID(boot)) != boot or uuid.UUID(boot).int == 0:
            raise ValueError("Invalid boot identity")
        return AcquisitionScope(boot, _namespace("net"), _namespace("time"))
    except (OSError, ValueError) as exc:
        raise AcquisitionError("Scope unavailable or invalid") from exc


def _clock_sample():
    before = time.monotonic_ns()
    wall = time.time_ns()
    after = time.monotonic_ns()
    if not (0 <= before <= after and wall > 0
            and after - before <= MAX_CLOCK_SAMPLE_NS):
        raise AcquisitionError("Clock sample invalid or too wide")
    return ClockSample(before, wall, after)


def _check_clock(started, finished):
    if (started.monotonic_after_ns > finished.monotonic_before_ns
            or started.realtime_ns > finished.realtime_ns):
        raise AcquisitionError("Clock order inconsistent")
    bounds = started.offset_bounds + finished.offset_bounds
    if max(bounds) - min(bounds) > MAX_CLOCK_SPREAD_NS:
        raise AcquisitionError("Clock offset spread exceeded")


def _payload_digest(payloads):
    """Order-sensitive SHA-256 of length-prefixed CT_NEW payloads, not wire bytes."""
    digest = hashlib.sha256(b"capstone:ctnew-payloads:v1\0")
    for data in payloads:
        digest.update(struct.pack("!I", len(data)))
        digest.update(data)
    return digest.hexdigest()


@dataclass(frozen=True)
class MixedConntrackSnapshot:
    scope: AcquisitionScope = field(repr=False)
    started: ClockSample
    finished: ClockSample
    raw_payloads: tuple[bytes, ...] = field(repr=False)
    projection: TcpProjection = field(repr=False)
    payload_sha256: str

    @property
    def records(self):
        return self.projection.records

    @property
    def record_count(self):
        return self.projection.record_count

    @property
    def payload_count(self):
        return self.projection.payload_count

    @property
    def excluded_count(self):
        return self.projection.excluded_count


def _acquire_raw(expected_scope):
    if not isinstance(expected_scope, AcquisitionScope):
        raise AcquisitionError("Explicit expected scope required")
    if read_scope() != expected_scope:
        raise AcquisitionError("Scope mismatch before acquisition")
    started = _clock_sample()
    try:
        with socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, 12) as sock:
            if read_scope() != expected_scope:
                raise AcquisitionError("Scope mismatch at socket creation")
            sock.bind((0, 0))
            raw = read_ipv4_dump(sock)
    except (OSError, DumpError) as exc:
        raise AcquisitionError("Conntrack transport failed") from exc
    finished = _clock_sample()
    if read_scope() != expected_scope:
        raise AcquisitionError("Scope mismatch after acquisition")
    _check_clock(started, finished)
    return started, finished, raw


def acquire_ipv4_tcp_snapshot(*, expected_scope: AcquisitionScope):
    """Acquire once in the current thread, with caller-approved expected scope.

    Strict TCP-only projection: any unsupported/malformed payload rejects
    the entire result. Empty is allowed. No record is silently discarded or
    deduplicated. Missing zone remains None. Returned raw payloads are private.
    Scope must remain stable; caller must not switch namespaces during the call.
    Timestamp brackets bound collection, not individual records' creation
    times, NAT validity, or alignment with an external kernel/audit clock.
    """
    started, finished, raw = _acquire_raw(expected_scope)
    try:
        records = tuple(decode_ipv4_tcp_record(data) for data in raw)
    except ValueError as exc:
        raise AcquisitionError("Unsupported or invalid Conntrack payload") from exc
    return ConntrackSnapshot(expected_scope, started, finished,
                             raw, records, _payload_digest(raw))


def acquire_ipv4_mixed_snapshot(*, expected_scope: AcquisitionScope):
    """Explicit mixed-protocol path; retain all raw payloads and their digest.

    TCP records have original payload indices; other classified protocols
    have explicit exclusion entries. Exclusions establish no valid flow,
    lifetime or ownership. Scope/time/transport guards are identical to the
    strict TCP-only API, which continues rejecting any non-TCP payload.
    """
    started, finished, raw = _acquire_raw(expected_scope)
    try:
        projection = project_ipv4_tcp_payloads(raw)
    except ValueError as exc:
        raise AcquisitionError("Invalid mixed Conntrack payload") from exc
    return MixedConntrackSnapshot(expected_scope, started, finished, raw,
                                  projection, _payload_digest(raw))
