"""Phase 14A foundation: single leader exec identity comparison.

A private external trace is supplied by the caller, not authenticated here.
The self reference reads only the calling process; it is never a historical
operation-time witness. No trace attachment, child launch, audit binding,
privilege changes, storage or review. Narrow initial PID/user namespace,
zero time-offset subset; no fork/exit, exec chains or nonleader support.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import re
import threading

from .conntrack_acquisition import (
    AcquisitionError, AcquisitionScope, ClockSample, NamespaceIdentity,
    read_scope, _namespace, _clock_sample, _check_clock, MAX_CLOCK_SAMPLE_NS,
)

UINT64_MAX = (1 << 64) - 1
PID_MAX = (1 << 31) - 1
EUID_MAX = (1 << 32) - 2
MAX_TRACE_BYTES = 1024
MAX_WINDOW_NS = 30_000_000_000
MAX_PROC_BYTES = 65536


class ProcessIdentityError(ValueError):
    """Unsupported or inconsistent identity observation."""


@dataclass(frozen=True, repr=False)
class ProcessScope:
    acquisition: AcquisitionScope
    pid_namespace: NamespaceIdentity
    user_namespace: NamespaceIdentity


@dataclass(frozen=True, repr=False)
class ProcessIdentity:
    pid: int
    ppid: int
    euid: int
    start_ticks: int


@dataclass(frozen=True, repr=False)
class ExecObservation:
    scope: ProcessScope
    identity: ProcessIdentity
    tid: int
    monotonic_ns: int
    start_boottime_ns: int


@dataclass(frozen=True)
class ExecCapture:
    observation: ExecObservation = field(repr=False)
    raw: bytes = field(repr=False)
    raw_sha256: str = field(repr=False)
    window_start_ns: int
    window_end_ns: int
    clk_tck: int
    capture_completeness_verified: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class SelfState:
    scope: ProcessScope
    identity: ProcessIdentity
    clk_tck: int


@dataclass(frozen=True)
class SelfReference:
    state: SelfState = field(repr=False)
    started: ClockSample
    finished: ClockSample
    operation_time_witness: bool = field(default=False, init=False)


@dataclass(frozen=True)
class IdentityComparison:
    identity_fields_match: bool
    external_witness_authenticated: bool = field(default=False, init=False)
    capture_completeness_verified: bool = field(default=False, init=False)
    operation_time_verified: bool = field(default=False, init=False)
    audit_serial_bound: bool = field(default=False, init=False)
    review_created: bool = field(default=False, init=False)


def _uint(value, maximum=UINT64_MAX, *, positive=False):
    return type(value) is int and int(positive) <= value <= maximum


def _number(raw, maximum=UINT64_MAX, *, positive=False):
    if not isinstance(raw, bytes) or not re.fullmatch(rb"(0|[1-9][0-9]{0,19})", raw):
        raise ProcessIdentityError("Invalid canonical decimal field")
    value = int(raw)
    if not _uint(value, maximum, positive=positive):
        raise ProcessIdentityError("Numeric field out of bounds")
    return value


def _tick_rate(value):
    # Restrict conversion to the integral ns-per-USER_HZ case.
    if (not _uint(value, 1_000_000_000, positive=True)
            or 1_000_000_000 % value):
        raise ProcessIdentityError("Unsupported clock tick rate")
    return value


def _start_ticks(boottime_ns, clk_tck):
    if not _uint(boottime_ns):
        raise ProcessIdentityError("Invalid start boottime")
    return boottime_ns // (1_000_000_000 // _tick_rate(clk_tck))


def _valid_namespace(value):
    return (isinstance(value, NamespaceIdentity)
            and _uint(value.device)
            and _uint(value.inode, positive=True))


def _check_scope(scope):
    if (not isinstance(scope, ProcessScope)
            or not isinstance(scope.acquisition, AcquisitionScope)
            or not isinstance(scope.acquisition.boot_id, str)
            or not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
                                scope.acquisition.boot_id)
            or scope.acquisition.boot_id == "00000000-0000-0000-0000-000000000000"
            or not all(_valid_namespace(x) for x in (
                scope.acquisition.network, scope.acquisition.clock,
                scope.pid_namespace, scope.user_namespace))):
        raise ProcessIdentityError("Explicit valid process scope required")


def decode_single_exec_capture(raw, *, expected_scope: ProcessScope,
                               window_start_ns: int, window_end_ns: int,
                               clk_tck: int, loss_state: str):
    """Decode exactly one externally captured P1 EXEC line.

    Columns (tab separated, ASCII, LF terminated):
    P1 EXEC monotonic_ns tgid tid ppid euid pidns_level userns_level
    pidns_inode userns_inode netns_inode timens_inode start_boottime_ns

    The trace provider must use host monotonic time and operation-time
    kernel identity fields, initial PID/user namespaces and independently
    approved zero time offsets. Scope boot/device/clock provenance and
    loss_state are supplied externally, not derived from the raw line.
    This is a new proposed transport format, not an existing bpftrace log.
    """
    _check_scope(expected_scope)
    _tick_rate(clk_tck)
    if (not _uint(window_start_ns) or not _uint(window_end_ns)
            or not 0 < window_end_ns - window_start_ns <= MAX_WINDOW_NS
            or loss_state != "none_reported"):
        raise ProcessIdentityError("Invalid capture window or loss state")
    if (not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_TRACE_BYTES
            or not raw.endswith(b"\n") or raw.count(b"\n") != 1):
        raise ProcessIdentityError("Exactly one bounded exec line required")
    fields = raw[:-1].split(b"\t")
    if len(fields) != 14 or fields[:2] != [b"P1", b"EXEC"]:
        raise ProcessIdentityError("Unsupported trace record")
    (mono, pid, tid, ppid, euid, pid_level, user_level,
     pid_ns, user_ns, net_ns, time_ns, birth) = (
        _number(x) for x in fields[2:])
    if (not window_start_ns <= mono <= window_end_ns or mono == 0
            or not _uint(pid, PID_MAX, positive=True) or tid != pid
            or not _uint(ppid, PID_MAX) or not _uint(euid, EUID_MAX)
            or pid_level != 0 or user_level != 0):
        raise ProcessIdentityError("Unsupported exec identity or time")
    if (pid_ns, user_ns, net_ns, time_ns) != (
            expected_scope.pid_namespace.inode, expected_scope.user_namespace.inode,
            expected_scope.acquisition.network.inode, expected_scope.acquisition.clock.inode):
        raise ProcessIdentityError("Exec namespace mismatch")
    identity = ProcessIdentity(pid, ppid, euid, _start_ticks(birth, clk_tck))
    row = ExecObservation(expected_scope, identity, tid, mono, birth)
    return ExecCapture(row, raw, hashlib.sha256(raw).hexdigest(),
                       window_start_ns, window_end_ns, clk_tck)


def _read_bounded(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_PROC_BYTES + 1)
    if not data or len(data) > MAX_PROC_BYTES:
        raise ProcessIdentityError("Invalid proc reference size")
    return data


def _parse_stat(data):
    # comm may contain spaces, ')' and newline; use the final ')'.
    if not isinstance(data, bytes) or len(data) > MAX_PROC_BYTES:
        raise ProcessIdentityError("Invalid proc stat")
    prefix, sep, tail = data.rpartition(b")")
    if not sep or not tail.startswith(b" "):
        raise ProcessIdentityError("Invalid proc stat framing")
    pid, sep, _ = prefix.partition(b" (")
    if not sep:
        raise ProcessIdentityError("Invalid proc stat identity")
    fields = tail.split()
    if len(fields) < 20 or len(fields[0]) != 1:
        raise ProcessIdentityError("Missing proc stat fields")
    return (_number(pid, PID_MAX, positive=True),
            _number(fields[1], PID_MAX),
            _number(fields[19]))


def _require_zero_offsets(data):
    rows = {}
    for line in data.splitlines():
        fields = line.split()
        if (len(fields) != 3 or fields[0] not in (b"monotonic", b"boottime")
                or fields[0] in rows or fields[1:] != [b"0", b"0"]):
            raise ProcessIdentityError("Unsupported time namespace offsets")
        rows[fields[0]] = True
    if set(rows) != {b"monotonic", b"boottime"}:
        raise ProcessIdentityError("Missing time namespace offsets")


def read_process_scope():
    """Read current scope for comparison against independently approved scope."""
    try:
        scope = ProcessScope(read_scope(), _namespace("pid"), _namespace("user"))
        _check_scope(scope)
        return scope
    except (AcquisitionError, OSError) as exc:
        raise ProcessIdentityError("Process scope unavailable") from exc


def _self_state(expected_scope):
    scope = read_process_scope()
    if scope != expected_scope:
        raise ProcessIdentityError("Reference scope mismatch")
    # timens_offsets describes time_for_children, not necessarily current time.
    if _namespace("time_for_children") != scope.acquisition.clock:
        raise ProcessIdentityError("Reference child time namespace differs")
    _require_zero_offsets(_read_bounded("/proc/self/timens_offsets"))
    if _namespace("time_for_children") != scope.acquisition.clock:
        raise ProcessIdentityError("Reference child time namespace changed")
    pid, ppid, ticks = _parse_stat(_read_bounded("/proc/self/stat"))
    if pid != os.getpid() or pid != threading.get_native_id() or ppid != os.getppid():
        raise ProcessIdentityError("Reference must be the calling process leader")
    euid = os.geteuid()
    if not _uint(euid, EUID_MAX):
        raise ProcessIdentityError("Invalid effective UID")
    return SelfState(scope, ProcessIdentity(pid, ppid, euid, ticks),
                     _tick_rate(os.sysconf("SC_CLK_TCK")))


def read_self_reference(*, expected_scope: ProcessScope):
    """Explicit current leader-only proc reference; never inspect another PID.

    Read state twice inside clock brackets. Equality cannot exclude transient
    changes. The caller must keep namespaces and process state stable.
    This does not independently determine initial namespace levels.
    """
    _check_scope(expected_scope)
    try:
        started = _clock_sample()
        before = _self_state(expected_scope)
        after = _self_state(expected_scope)
        finished = _clock_sample()
        _check_clock(started, finished)
        if before != after or read_process_scope() != expected_scope:
            raise ProcessIdentityError("Reference identity changed")
        if finished.monotonic_after_ns - started.monotonic_before_ns > MAX_WINDOW_NS:
            raise ProcessIdentityError("Reference window too wide")
        return SelfReference(before, started, finished)
    except (OSError, AcquisitionError) as exc:
        raise ProcessIdentityError("Reference read or clock failed") from exc


def compare_exec_reference(capture: ExecCapture, reference: SelfReference):
    """Diagnostic match only; never generate the existing witness schema."""
    if not isinstance(capture, ExecCapture) or not isinstance(reference, SelfReference):
        raise ProcessIdentityError("Explicit capture and reference required")
    row = capture.observation
    # Re-decode original bytes rather than trust a reconstructed dataclass.
    verified = decode_single_exec_capture(
        capture.raw, expected_scope=row.scope,
        window_start_ns=capture.window_start_ns, window_end_ns=capture.window_end_ns,
        clk_tck=capture.clk_tck, loss_state="none_reported")
    if verified != capture:
        raise ProcessIdentityError("Capture content differs from raw")
    for sample in (reference.started, reference.finished):
        if (not isinstance(sample, ClockSample)
                or not _uint(sample.monotonic_before_ns)
                or not _uint(sample.monotonic_after_ns)
                or not _uint(sample.realtime_ns, positive=True)
                or not 0 <= sample.monotonic_after_ns - sample.monotonic_before_ns <= MAX_CLOCK_SAMPLE_NS):
            raise ProcessIdentityError("Invalid reference clock sample")
    try:
        _check_clock(reference.started, reference.finished)
    except AcquisitionError as exc:
        raise ProcessIdentityError("Reference clock mismatch") from exc
    if not (row.monotonic_ns <= reference.started.monotonic_before_ns
            <= reference.finished.monotonic_after_ns <= capture.window_end_ns):
        raise ProcessIdentityError("Reference outside post-exec capture window")
    return IdentityComparison(
        row.scope == reference.state.scope
        and row.identity == reference.state.identity
        and capture.clk_tck == reference.state.clk_tck)
